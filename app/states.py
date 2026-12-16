from datetime import date, timedelta

from app.errors import ConditionFailed, Forbidden, NotAllowed
from app.models import Claim
from app.schemas import ActionRequest

ROLES = ("quality", "warehouse", "lawyer", "supplier", "system")
RESPONSE_DAYS = 10
EDITABLE_FIELDS = (
    "supplier_name",
    "batch_number",
    "delivery_date",
    "defect_type",
    "defect_qty",
    "claim_amount",
)


class ClaimState:
    code = ""
    actions: dict[str, tuple[str, ...]] = {}

    def available_actions(self, role: str) -> list[str]:
        return [name for name, roles in self.actions.items() if role in roles]

    def handle(self, claim: Claim, action: str, role: str, data: ActionRequest) -> str:
        if action not in self.actions:
            raise NotAllowed(f"Действие {action} недопустимо в состоянии {self.code}")
        if role not in self.actions[action]:
            raise Forbidden(f"Роль {role} не может выполнить действие {action}")
        return getattr(self, action)(claim, data)

    def cancel(self, claim: Claim, data: ActionRequest) -> str:
        return "cancelled"


class Draft(ClaimState):
    code = "draft"
    actions = {"submit": ("quality",), "cancel": ("quality",)}

    def submit(self, claim: Claim, data: ActionRequest) -> str:
        for field in EDITABLE_FIELDS:
            value = getattr(data, field)
            if value is not None:
                setattr(claim, field, value)
        if claim.defect_qty <= 0 or claim.claim_amount <= 0:
            raise ConditionFailed("Количество брака и сумма рекламации должны быть больше 0")
        claim.warehouse_result = None
        claim.legal_result = None
        return "on_inspection"


class OnInspection(ClaimState):
    code = "on_inspection"
    actions = {
        "inspect": ("warehouse",),
        "legal_review": ("lawyer",),
        "cancel": ("quality",),
    }

    def inspect(self, claim: Claim, data: ActionRequest) -> str:
        if claim.warehouse_result is not None:
            raise ConditionFailed("Осмотр партии уже выполнен")
        if data.warehouse_result is None:
            raise ConditionFailed("Укажите warehouse_result")
        claim.warehouse_result = data.warehouse_result
        return self.next_status(claim)

    def legal_review(self, claim: Claim, data: ActionRequest) -> str:
        if claim.legal_result is not None:
            raise ConditionFailed("Проверка договора уже выполнена")
        if data.legal_result is None:
            raise ConditionFailed("Укажите legal_result")
        claim.legal_result = data.legal_result
        return self.next_status(claim)

    @staticmethod
    def next_status(claim: Claim) -> str:
        if claim.warehouse_result and claim.legal_result:
            return "inspected"
        return "on_inspection"


class Inspected(ClaimState):
    code = "inspected"
    actions = {
        "send": ("quality",),
        "reject": ("quality",),
        "return_for_rework": ("quality",),
        "cancel": ("quality",),
    }

    def send(self, claim: Claim, data: ActionRequest) -> str:
        if claim.warehouse_result != "confirmed" or claim.legal_result != "approved":
            raise ConditionFailed("Отправить можно, если брак подтверждён и юрист одобрил")
        claim.response_deadline = date.today() + timedelta(days=RESPONSE_DAYS)
        return "sent_to_supplier"

    def reject(self, claim: Claim, data: ActionRequest) -> str:
        if claim.warehouse_result != "not_confirmed":
            raise ConditionFailed("Отклонить можно только при неподтверждённом браке")
        return "rejected"

    def return_for_rework(self, claim: Claim, data: ActionRequest) -> str:
        if claim.warehouse_result != "confirmed" or claim.legal_result != "need_rework":
            raise ConditionFailed("Возврат возможен, если юрист запросил доработку")
        return "draft"


class SentToSupplier(ClaimState):
    code = "sent_to_supplier"
    actions = {
        "accept": ("supplier",),
        "decline": ("supplier",),
        "expire": ("system",),
    }

    def accept(self, claim: Claim, data: ActionRequest) -> str:
        return "satisfied"

    def decline(self, claim: Claim, data: ActionRequest) -> str:
        return "rejected"

    def expire(self, claim: Claim, data: ActionRequest) -> str:
        return "expired"


class Satisfied(ClaimState):
    code = "satisfied"


class Rejected(ClaimState):
    code = "rejected"


class Expired(ClaimState):
    code = "expired"


class Cancelled(ClaimState):
    code = "cancelled"


STATE_CLASSES = {
    cls.code: cls
    for cls in (
        Draft,
        OnInspection,
        Inspected,
        SentToSupplier,
        Satisfied,
        Rejected,
        Expired,
        Cancelled,
    )
}


def get_state(status: str) -> ClaimState:
    return STATE_CLASSES[status]()
