# Guest-only identity, with the park handling every change

Guests book without creating an account; there is no user table, and the Guest's name plus a phone number or an email address is their entire identity. Every cancellation goes through the park's Admin, who takes the call.

We chose this over registered accounts because a park front desk already works this way — it identifies people by phone number and does not expect them to remember a password. The cost is that a Guest cannot cancel or reschedule themselves, and that a reschedule is two steps (Admin cancels, Guest re-books online), which means the Slot is briefly available to anyone and the Guest may lose it. We accepted that race rather than build Slot holds, because a hold is a new state for every availability query to reason about.

Consequence worth knowing: because a Guest must be reachable, at least one of phone and email is required, and the confirmation code alone is never sufficient — it is always paired with the contact detail.
