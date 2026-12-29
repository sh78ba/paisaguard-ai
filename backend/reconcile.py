"""Flag possible matches in the user's ledger. A match never implies consent."""

from merchants import normalized


def reason(row, entry):
    if row.amount != entry.amount or row.kind != entry.kind:
        return None
    days = abs((row.date - entry.date).days)
    if days > 3:
        return None
    if (
        row.reference
        and entry.reference
        and row.reference.casefold() == entry.reference.casefold()
    ):
        return "Same reference and amount"
    if row.kind == "repayment" and row.destination_id == entry.destination_id:
        return "Possible card payment posted on both statements"
    if (
        row.kind == "transfer"
        and row.account_id == entry.account_id
        and row.destination_id == entry.destination_id
    ):
        return "Same internal movement"
    if (
        normalized(row.merchant)
        and normalized(row.merchant) == normalized(entry.merchant)
        and (days == 0 or row.account_id == entry.account_id)
    ):
        return "Same merchant and amount near this date"
    return None
