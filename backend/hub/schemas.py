from datetime import date
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, HttpUrl, StringConstraints, model_validator


def text(minimum, maximum):
    return StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum)


Stage = Literal["New", "Prospect", "Contacted", "Meeting booked", "Proposal sent",
                "Negotiating", "Confirmed", "Declined"]
Status = Literal["Planned", "In progress", "Delivered", "Canceled"]
Interest = Literal["Event sponsorship", "Brand activation", "In-kind partnership", "Media partnership", "Other"]
Cents = Annotated[int, Field(strict=True, ge=0, le=99_999_999_999)]
Id = Annotated[int, Field(strict=True, gt=0)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Inquiry(Input):
    event_id: Id
    organization: Annotated[str, text(1, 100)]
    contact_name: Annotated[str, text(1, 100)]
    email: Annotated[EmailStr, Field(max_length=160)]
    interest: Interest
    message: Annotated[str, text(0, 1200)] = ""


class Login(Input):
    email: Annotated[str, text(1, 160)]
    password: Annotated[str, Field(min_length=1, max_length=256)]


class PartnershipUpdate(Input):
    version: Id
    stage: Stage
    owner_id: Optional[Id] = None
    follow_up: Optional[date] = None
    next_action: Annotated[str, text(0, 240)] = ""
    proposed_cents: Optional[Cents] = None
    agreed_cents: Optional[Cents] = None

    @model_validator(mode="after")
    def confirmed_amount(self):
        if self.stage == "Confirmed" and self.agreed_cents is None:
            raise ValueError("Enter an agreed amount to confirm the sponsorship.")
        return self


def without_credentials(url: HttpUrl) -> HttpUrl:
    if url.username or url.password:
        raise ValueError("Use a proof URL without embedded credentials.")
    return url


ProofUrl = Annotated[HttpUrl, AfterValidator(without_credentials)]


class DeliverableInput(Input):
    title: Annotated[str, text(1, 140)]
    status: Status = "Planned"
    owner_id: Optional[Id] = None
    due_on: Optional[date] = None
    proof_url: Optional[ProofUrl] = None
    notes: Annotated[str, text(0, 1000)] = ""

    @model_validator(mode="after")
    def delivered_proof(self):
        if self.status == "Delivered" and self.proof_url is None:
            raise ValueError("Enter an HTTP or HTTPS proof link before marking delivered.")
        return self


class DeliverableUpdate(DeliverableInput):
    version: Id


class RecapRequest(Input):
    mode: Literal["draft", "template"] = "draft"


class Revision(Input):
    version: Id


class RecapEdit(Revision):
    body: Annotated[str, text(1, 30000)]
