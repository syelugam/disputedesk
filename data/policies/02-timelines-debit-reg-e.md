# Timelines for debit cards (Regulation E)

Debit card disputes are "notices of error" under Regulation E (12 CFR 1005.11). Simplified summary:

- **Notice window:** the notice must reach us within **60 days** after we sent the statement showing the error.
  If the cardholder reports orally we may ask for written confirmation within **10 business days**.
- **Investigation:** we must investigate and decide whether an error occurred within **10 business days**
  of receiving the notice.
- **Extended investigation:** we may take up to **45 calendar days** only if we **provisionally credit**
  the disputed amount within those 10 business days. For a suspected unauthorised transfer we may withhold up to **$50**
  of the provisional credit as the regulation allows. We must tell the cardholder the amount and date of the
  provisional credit within **2 business days** of crediting it.
- **Longer limits:** **90 days** instead of 45 for point-of-sale debit card transactions, transactions not
  initiated within a state, and transfers within 30 days after the account's first deposit
  (and **20 business days** instead of 10 for an account within 30 days of its first deposit).
- **Results:** report results within **3 business days** after finishing the investigation, and correct
  an error within **1 business day** of determining it occurred.

Internal rule: DisputeDesk computes the deadline for every debit dispute and escalates any case whose
10-business-day decision point is **3 business days or fewer** away.
