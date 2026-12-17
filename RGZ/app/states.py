class DomainError(Exception):
    def __init__(self, status, code, detail):
        self.status = status
        self.code = code
        self.detail = detail


def require(condition, detail):
    if not condition:
        raise DomainError(422, 'condition_failed', detail)


class State:
    actions = {}

    def execute(self, item, action, role, payload):
        if action not in self.actions:
            raise DomainError(409, 'invalid_action', 'Действие недоступно в текущем состоянии')
        allowed, handler = self.actions[action]
        if role != allowed:
            raise DomainError(403, 'forbidden', 'Роль не может выполнить действие')
        changes = payload.model_dump(exclude_unset=True, exclude={'comment'})
        if action != 'edit' and changes:
            raise DomainError(422, 'invalid_fields', 'Поля можно изменять только действием edit')
        getattr(self, handler)(item, changes)

    def available(self, role):
        return [action for action, (allowed, _) in self.actions.items() if allowed == role]

    def edit(self, item, changes):
        require(bool(changes) and all(v is not None for v in changes.values()), 'Укажите непустые изменяемые поля')
        for key, value in changes.items():
            setattr(item, key, value)
        item.documents_result = None
        item.scores_result = None

    def submit(self, item, changes):
        require(item.consent, 'Необходимо согласие абитуриента')
        item.status = 'submitted'

    def cancel(self, item, changes):
        item.status = 'cancelled'

    def expire(self, item, changes):
        item.status = 'expired'


class Draft(State):
    actions = {'edit': ('applicant', 'edit'), 'submit': ('applicant', 'submit'), 'cancel': ('applicant', 'cancel')}


class Submitted(State):
    actions = {'start_check': ('secretary', 'start_check'), 'cancel': ('applicant', 'cancel')}

    def start_check(self, item, changes):
        item.documents_result = None
        item.scores_result = None
        item.status = 'checking'


class Revision(State):
    actions = {'edit': ('applicant', 'edit'), 'resubmit': ('applicant', 'submit'), 'cancel': ('applicant', 'cancel'), 'expire': ('system', 'expire')}


class Checking(State):
    actions = {'check_documents': ('secretary', 'check_documents'), 'check_scores': ('secretary', 'check_scores'), 'join_checks': ('system', 'join_checks'), 'cancel': ('applicant', 'cancel')}

    def check_documents(self, item, changes):
        require(item.documents_result is None, 'Документы уже проверены')
        item.documents_result = item.documents_complete

    def check_scores(self, item, changes):
        require(item.scores_result is None, 'Баллы уже проверены')
        item.scores_result = item.exam_score >= 150

    def join_checks(self, item, changes):
        require(item.documents_result is not None and item.scores_result is not None, 'Обе проверки должны завершиться')
        item.status = 'commission' if item.documents_result and item.scores_result else 'revision' if not item.documents_result else 'rejected'


class Commission(State):
    actions = {'admit': ('commission', 'admit'), 'reject': ('commission', 'reject'), 'cancel': ('applicant', 'cancel')}

    def admit(self, item, changes):
        require(item.exam_score >= 180 and item.consent, 'Для зачисления требуется минимум 180 баллов и согласие')
        item.status = 'admitted'

    def reject(self, item, changes):
        require(item.exam_score < 180, 'Отказ возможен при балле ниже 180')
        item.status = 'rejected'


class Admitted(State):
    pass


class Rejected(State):
    pass


class Cancelled(State):
    pass


class Expired(State):
    pass


STATES = dict(zip(('draft', 'submitted', 'revision', 'checking', 'commission', 'admitted', 'rejected', 'cancelled', 'expired'), (Draft, Submitted, Revision, Checking, Commission, Admitted, Rejected, Cancelled, Expired)))
