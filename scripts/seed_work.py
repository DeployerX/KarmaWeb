#!/usr/bin/env python3
"""Seed generator, part 2: units, functions, workflows, tasks and the work-layer links.

Two units are decomposed fully:
  unit-clinic-outpatient      an independent outpatient clinic (business)
  unit-household-in-urban     an urban household in India (household)
Five more household segments are seeded with published spending shares only.

Vocabulary: O*NET 31.0 Detailed Work Activity (DWA) IDs for paid work, ICATUS 2016 codes for
unpaid household work. Every DWA ID is checked against data/ by scripts/extract_onet.py.
Reach figures come from Eurostat LFS (paid) and MoSPI TUS 2024 (unpaid). The automatability
rating is editorial and says so.
"""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: os.path.join(ROOT, "data", f)

def rows(name):
    with open(D(name), newline="") as f: return list(csv.DictReader(f))

# ---------------------------------------------------------------- reach figures
LFS = {r["isco08"]: float(r["thousand_persons"]) for r in rows("eurostat_lfsa_egai2d_EU27_2024.csv")}
TOTAL_EMP = LFS["TOTAL"]
ISCO_OF = {  # O*NET-SOC proxy occupation -> ISCO-08 two-digit group (editorial mapping; ISCO-08 unit groups in the note)
    "29-1215.00": ("OC22", "ISCO-08 2211 Generalist medical practitioners, in group 22 Health professionals"),
    "29-1141.00": ("OC22", "ISCO-08 2221 Nursing professionals, in group 22 Health professionals"),
    "31-9092.00": ("OC32", "ISCO-08 3256 Medical assistants, in group 32 Health associate professionals"),
    "43-6013.00": ("OC33", "ISCO-08 3344 Medical secretaries, in group 33 Business and administration associate professionals"),
    "43-3021.00": ("OC43", "ISCO-08 4311 Accounting and bookkeeping clerks, in group 43 Numerical and material recording clerks"),
    "43-4171.00": ("OC42", "ISCO-08 4226 Receptionists (general), in group 42 Customer services clerks"),
    "11-9111.00": ("OC13", "ISCO-08 1342 Health services managers, in group 13 Production and specialised services managers"),
}
def paid_reach(occ):
    g, mapping = ISCO_OF[occ]
    return {"measure": "employed_share_pct", "value": round(LFS[g] / TOTAL_EMP * 100, 2), "geo": "EU27", "year": 2024,
            "granularity": "occupation_group", "mapping": mapping, "source": "eurostat-lfsa-egai2d"}
TUS = {  # urban India participation rate on a normal day, persons aged 6+ (TUS 2024)
    "domestic": 53.9, "care": 24.5}
def unpaid_reach(kind):
    label = {"domestic": "ICATUS division 3 (unpaid domestic services for household members)",
             "care": "ICATUS division 4 (unpaid caregiving services for household members)"}[kind]
    return {"measure": "participation_rate_pct", "value": TUS[kind], "geo": "IN-urban", "year": 2024,
            "granularity": "activity_division", "mapping": label + "; the whole division, so an upper bound for this task", "source": "mospi-tus-2024"}

# ---------------------------------------------------------------- helpers
def flow(kind, basis="qualitative", note=None, paid=None, measure=None):
    f = {"type": kind, "basis": basis}
    if kind == "time_labour": f["paid"] = bool(paid)
    if measure: f["measure"] = measure
    if note: f["note"] = note
    return f
INFO = lambda note=None: flow("information", note=note)
GOODS = lambda note=None: flow("goods_materials", note=note)
TRUST = lambda note=None: flow("trust", note=note)
def LINK(target, artifact, *flows, strength="unrated", note=None):
    l = {"id": target, "flows": list(flows), "strength": strength, "artifact": artifact}
    if note: l["note"] = note
    return l

def lifecycle(stage, since, note, evidence="plausible", sources=None, merged_into=None, replaced_by=None):
    lc = {"stage": stage, "note": note, "evidence": evidence}
    if since: lc["since"] = since
    if sources: lc["sources"] = sources
    if merged_into: lc["merged_into"] = merged_into
    if replaced_by: lc["replaced_by"] = replaced_by
    return lc
ACTIVE = lambda note="Done by people with ordinary tools.": lifecycle("active", None, note)

def task(id_, name, parent, desc, mode, dwa, occ, reach, ai, ai_why, life, outs=None, icatus=None, gwa=None, notes=None):
    cls = {"onet_dwa": dwa}
    if icatus: cls["icatus"] = icatus
    if gwa: cls["onet_gwa"] = gwa
    n = {"id": id_, "name": name, "kind": "task", "parent": parent, "description": desc, "work_mode": mode,
         "classification": cls,
         "score_inputs": {"proxy_occupation": occ, "reach": reach, "ai_automatability": {"value": ai, "basis": "editorial", "rationale": ai_why}},
         "lifecycle": life, "sources": ["onet-31-0"] + (["icatus-2016"] if icatus else [])}
    if outs: n["outputs_to"] = outs
    if notes: n["notes"] = notes
    return n

def wf(id_, name, parent, desc, mode):
    return {"id": id_, "name": name, "kind": "workflow", "parent": parent, "description": desc, "work_mode": mode}
def fn(id_, name, parent, desc, icatus=None):
    n = {"id": id_, "name": name, "kind": "function", "parent": parent, "description": desc}
    if icatus: n["classification"] = {"icatus": icatus}; n["sources"] = ["icatus-2016"]
    return n

def build_work_layer():
    N = {}
    add = lambda n: N.__setitem__(n["id"], n)

    # ============================================================ CLINIC
    C = "unit-clinic-outpatient"
    add({"id": C, "name": "Outpatient clinic (independent medical practice)", "kind": "unit", "parent": "unit-type-business", "unit_type": "business",
         "industries": ["isic-8620", "isic-q"],
         "description": "A small practice where patients are seen without an overnight stay: one to a few clinicians, a few support staff, no inpatient beds. Examples are a family doctor's clinic or a dental practice.",
         "metrics": {"micro_enterprises_in_division_86": {"value": 2105956.0, "unit": "enterprises with 0-9 persons employed (NACE Q86, human health activities)", "geo": "EU27", "year": 2023, "source": "eurostat-sbs-sc-ovw",
                                                         "note": "Division level, so it also counts hospitals' smallest peers and other health practices. It sizes the market; it is not a count of clinics."}},
         "ai_needs": ["Take and schedule appointment requests by phone, chat or message without a receptionist on every call.",
                      "Draft visit notes and billing codes from the consultation so clinicians review rather than type.",
                      "Send reminders, collect payment and reconcile it automatically.",
                      "Keep stock of consumables and reorder before they run out."],
         "country_variants": [{"country": "IN", "codes": {"nic": "8620", "nic_subclass": ["86201", "86202"]},
                               "notes": "In India the same unit falls under NIC 86201 (medical practice) or 86202 (dental practice). Payment tasks add UPI and cash alongside cards. India-specific workflows are still to be added by regional contributors."}],
         "sources": ["isic-rev4", "nic-2008", "naics-2022", "eurostat-sbs-sc-ovw"]})
    fA, fB, fC, fD, fE = "fn-clinic-patient-access", "fn-clinic-clinical-care", "fn-clinic-billing-and-payments", "fn-clinic-staffing", "fn-clinic-supplies"
    add(fn(fA, "Patient access (intake and scheduling)", C, "Getting a patient from a request to a seat in front of a clinician, with a record ready."))
    add(fn(fB, "Clinical care", C, "Taking history, examining, deciding on treatment and documenting the visit."))
    add(fn(fC, "Billing and payments", C, "Turning a visit into an invoice, collecting payment and checking the books."))
    add(fn(fD, "Staffing (hiring and rostering)", C, "Finding, hiring and scheduling the people who run the clinic."))
    add(fn(fE, "Supplies and inventory", C, "Keeping consumables and equipment available."))
    wBook, wReg, wCons, wRx, wBill, wHire, wStock = ("wf-clinic-book-appointment", "wf-clinic-register-patient", "wf-clinic-consultation",
        "wf-clinic-prescribe-and-refer", "wf-clinic-bill-visit", "wf-clinic-hire-staff", "wf-clinic-restock-supplies")
    add(wf(wBook, "Book an appointment", fA, "From a patient's request to a confirmed, reminded slot.", "paid"))
    add(wf(wReg, "Register a patient", fA, "Collect identity and contact details and open a record.", "paid"))
    add(wf(wCons, "Run a consultation", fB, "Vitals, history, examination, explanation and documentation of one visit.", "paid"))
    add(wf(wRx, "Prescribe and refer", fB, "Orders, prescriptions and referrals that follow a consultation.", "paid"))
    add(wf(wBill, "Bill a visit", fC, "Code the visit, invoice, collect and reconcile.", "paid"))
    add(wf(wHire, "Hire and roster staff", fD, "Recruit, hire and schedule clinic staff.", "paid"))
    add(wf(wStock, "Restock supplies", fE, "Count consumables and order what is low.", "paid"))

    t = lambda *a, **k: add(task(*a, **k))
    t("task-clinic-receive-appointment-request", "Receive an appointment request", wBook,
      "Answer the phone, a walk-in or a message and note who wants to be seen, when and why.", "paid",
      ["4.A.4.a.3.c.11", "4.A.4.a.5.j.2"], "43-4171.00", paid_reach("43-4171.00"), 4,
      "Voice and chat assistants can take routine requests; urgent or unclear cases must pass to a person.",
      ACTIVE(), [LINK("task-clinic-schedule-appointment", "appointment request (patient, preferred time, reason)", INFO())])
    t("task-clinic-schedule-appointment", "Schedule the appointment", wBook,
      "Match the request to a clinician's open slot and confirm it.", "paid", ["4.A.2.b.5.c.2"], "43-6013.00", paid_reach("43-6013.00"), 5,
      "A rule-based calendar problem with clear constraints.", ACTIVE(),
      [LINK("task-clinic-send-appointment-reminder", "confirmed slot", INFO())])
    t("task-clinic-send-appointment-reminder", "Send an appointment reminder", wBook,
      "Notify the patient of the time and place shortly before the visit.", "paid", ["4.A.4.a.3.c.7"], "43-4171.00", paid_reach("43-4171.00"), 5,
      "A message sent on a timer from calendar data.",
      lifecycle("automated", "2010", "Reminders by text message or automated call are widely sent by software; staff only handle replies. The year is approximate and needs a citation."),
      [LINK("task-hh-accompany-to-clinic", "reminder message", INFO(), flow("trust", note="A reminder from the clinic is a prompt the household acts on."))])
    t("task-clinic-collect-patient-details", "Collect patient details", wReg,
      "Ask for or scan identity, contact and insurance details at the first visit.", "paid", ["4.A.1.a.1.w.1"], "43-6013.00", paid_reach("43-6013.00"), 4,
      "Forms, ID scanning and pre-visit links can capture this; consent and identity checks need a person for edge cases.", ACTIVE(),
      [LINK("task-clinic-create-patient-record", "identity and contact details", INFO())])
    t("task-clinic-create-patient-record", "Create the patient record", wReg,
      "Open a record and enter the details in the practice's record system.", "paid", ["4.A.3.b.6.k.5"], "43-6013.00", paid_reach("43-6013.00"), 4,
      "Structured data entry that can be filled from a form or scan.", ACTIVE(),
      [LINK("task-clinic-record-vitals", "patient record", INFO())])
    t("task-clinic-record-vitals", "Record vital signs", wCons,
      "Measure and write down blood pressure, pulse, temperature and weight.", "paid", ["4.A.3.b.6.k.3"], "31-9092.00", paid_reach("31-9092.00"), 3,
      "Devices can send readings straight to the record; the measurement itself still needs hands and a patient.",
      lifecycle("improved", "2010", "Digital monitors and thermometers replace manual cuffs and mercury devices, and some push readings to the record. People still take the measurement. The year is approximate and needs a citation."),
      [LINK("task-clinic-take-history", "vital signs", INFO())])
    t("task-clinic-take-history", "Take the patient's history", wCons,
      "Ask about symptoms, history and current medicines.", "paid", ["4.A.1.a.1.l.2"], "29-1215.00", paid_reach("29-1215.00"), 3,
      "Structured pre-visit questionnaires can collect most of it; judgement on what to ask next stays with the clinician.", ACTIVE(),
      [LINK("task-clinic-order-diagnostic-test", "history and suspected causes", INFO()), LINK("task-clinic-examine-and-diagnose", "history", INFO())])
    t("task-clinic-order-diagnostic-test", "Order a diagnostic test", wRx,
      "Request a lab test or scan when the history calls for it.", "paid", ["4.A.4.c.3.b.1"], "29-1215.00", paid_reach("29-1215.00"), 3,
      "Order sets can be suggested automatically; the clinician decides.", ACTIVE(),
      [LINK("task-clinic-examine-and-diagnose", "test results", INFO())])
    t("task-clinic-examine-and-diagnose", "Examine and diagnose", wCons,
      "Examine the patient, weigh test results and reach a working diagnosis.", "paid", ["4.A.2.a.4.f.3"], "29-1215.00", paid_reach("29-1215.00"), 2,
      "Decision support can help; the physical examination and the responsibility remain human.", ACTIVE(),
      [LINK("task-clinic-explain-results-and-plan", "diagnosis and plan", INFO(), TRUST("The patient relies on the clinician's judgement.")),
       LINK("task-clinic-prescribe-treatment", "diagnosis", INFO()), LINK("task-clinic-refer-patient", "diagnosis", INFO()),
       LINK("task-clinic-document-visit", "findings", INFO())])
    t("task-clinic-explain-results-and-plan", "Explain results and the plan", wCons,
      "Tell the patient and family what was found and what happens next.", "paid", ["4.A.4.a.1.e.5"], "29-1215.00", paid_reach("29-1215.00"), 2,
      "Drafts and translations can help; trust and tailoring to the person are the point of the task.", ACTIVE())
    t("task-clinic-write-paper-case-note", "Write the case note on paper", wCons,
      "Handwrite the findings in the patient's paper file.", "paid", ["4.A.3.b.6.k.4"], "29-1215.00", paid_reach("29-1215.00"), 3,
      "Digitising it is the step that matters; handwriting is hard to automate directly.",
      lifecycle("merged", "2010", "Paper notes and the later typing-up step were folded into one action, documenting the visit in the record. The year is approximate and needs a citation.", merged_into="task-clinic-document-visit"))
    t("task-clinic-enter-note-into-record", "Type the note into the record afterwards", wCons,
      "Re-enter the paper note into the electronic record after the visit.", "paid", ["4.A.3.b.6.k.4"], "43-6013.00", paid_reach("43-6013.00"), 4,
      "Pure re-keying that disappears when the note is written once.",
      lifecycle("merged", "2010", "The second keying step was removed once clinicians wrote notes directly in the record. The year is approximate and needs a citation.", merged_into="task-clinic-document-visit"))
    t("task-clinic-document-visit", "Document the visit", wCons,
      "Write the visit note directly in the record: findings, diagnosis and plan.", "paid", ["4.A.3.b.6.k.4", "4.A.3.b.6.f.1"], "29-1215.00", paid_reach("29-1215.00"), 4,
      "Drafting can be automated from the consultation; the clinician reviews and signs.", ACTIVE("The merged form of paper note writing and re-typing."),
      [LINK("task-clinic-code-visit-for-billing", "visit note", INFO())])
    t("task-clinic-draft-note-from-audio", "Draft the visit note from the consultation audio", wCons,
      "Software listens to the consultation and drafts the note for the clinician to edit and sign.", "paid", ["4.A.3.b.6.k.4", "4.A.3.b.6.h.16"], "43-6013.00", paid_reach("43-6013.00"), 4,
      "Speech-to-text plus summarising is the core of current ambient scribe products; errors mean review is required.",
      lifecycle("emerging", "2024", "A randomised trial of 238 outpatient physicians (November 2024 to January 2025) found one ambient AI scribe cut time in note by 9.5% against usual care and another showed no significant change; clinicians reported occasional clinically significant inaccuracies.",
                evidence="cited", sources=["nejm-ai-ambient-scribe-2025", "jama-netw-open-ai-scribe-2025"]),
      [LINK("task-clinic-document-visit", "draft visit note", INFO())])
    t("task-clinic-prescribe-treatment", "Prescribe treatment", wRx,
      "Choose and issue a medicine or other treatment.", "paid", ["4.A.4.c.3.f.3"], "29-1215.00", paid_reach("29-1215.00"), 2,
      "Interaction and dosage checks can be automated; the decision and accountability stay human.", ACTIVE(),
      [LINK("task-hh-give-medication-as-prescribed", "prescription and instructions", INFO(), TRUST("The household follows the prescription on the clinician's authority."))])
    t("task-clinic-refer-patient", "Refer the patient onward", wRx,
      "Send the patient to a specialist, hospital or lab.", "paid", ["4.A.4.a.5.a.2"], "29-1215.00", paid_reach("29-1215.00"), 3,
      "Letters and routing can be generated; choosing where to refer takes judgement.", ACTIVE(),
      [LINK("unit-type-business", "referral letter to another provider", INFO(), TRUST())])
    t("task-clinic-code-visit-for-billing", "Code the visit for billing", wBill,
      "Turn the note into billable items and codes.", "paid", ["4.A.4.c.1.c.3"], "31-9092.00", paid_reach("31-9092.00"), 4,
      "Coding from a structured note is rule-heavy and suited to assisted coding.", ACTIVE(),
      [LINK("task-clinic-issue-invoice", "billable items", INFO())])
    t("task-clinic-issue-invoice", "Issue the invoice", wBill,
      "Prepare and send the bill to the patient or payer.", "paid", ["4.A.3.b.6.a.1"], "43-3021.00", paid_reach("43-3021.00"), 5,
      "Generated directly from the coded items.", ACTIVE(),
      [LINK("task-hh-pay-clinic-bill", "invoice", INFO(), flow("money", note="A claim for payment; the amount is set by the clinic's price list."))])
    t("task-clinic-collect-payment", "Collect the payment", wBill,
      "Receive the payment by card, transfer or cash and record it.", "paid", ["4.A.4.c.3.d.1"], "43-4171.00", paid_reach("43-4171.00"), 5,
      "Digital payments confirm themselves; cash needs a person.", ACTIVE(),
      [LINK("task-clinic-reconcile-payments", "payment record", INFO(), flow("money", note="Money received, matched later against invoices."))])
    t("task-clinic-reconcile-payments", "Reconcile payments with invoices", wBill,
      "Match payments received to invoices and chase differences.", "paid", ["4.A.2.a.2.d.1"], "43-3021.00", paid_reach("43-3021.00"), 5,
      "Matching two lists is a standard automated reconciliation.", ACTIVE())
    t("task-clinic-recruit-candidates", "Recruit candidates", wHire,
      "Advertise a vacancy and gather applicants.", "paid", ["4.A.4.c.2.a.5"], "11-9111.00", paid_reach("11-9111.00"), 3,
      "Posting and screening can be assisted; judging fit is not routine.", ACTIVE(),
      [LINK("task-clinic-hire-staff", "shortlist", INFO())])
    t("task-clinic-hire-staff", "Hire staff", wHire,
      "Interview, choose and employ a new team member.", "paid", ["4.A.4.c.2.a.3"], "11-9111.00", paid_reach("11-9111.00"), 2,
      "Paperwork can be automated; the choice rests on judgement and trust.", ACTIVE(),
      [LINK("task-clinic-prepare-staff-schedule", "new team member's availability", INFO()),
       LINK("unit-type-household", "employment of a household member", flow("time_labour", paid=True, note="Paid labour supplied by a person from a household."), flow("money", note="Wages."))])
    t("task-clinic-prepare-staff-schedule", "Prepare the staff roster", wHire,
      "Assign people to days and sessions.", "paid", ["4.A.4.b.1.f.2"], "11-9111.00", paid_reach("11-9111.00"), 4,
      "A constraint-satisfaction task over availability and leave.", ACTIVE(),
      [LINK("task-clinic-schedule-appointment", "clinician availability", INFO())])
    t("task-clinic-inventory-supplies", "Count supplies", wStock,
      "Check stock of gloves, syringes, medicines and consumables.", "paid", ["4.A.4.c.3.g.3"], "31-9092.00", paid_reach("31-9092.00"), 4,
      "Counting by barcode or usage logs can replace manual counts; shelves still need a person for physical checks.", ACTIVE(),
      [LINK("task-clinic-order-supplies", "stock levels", INFO())])
    t("task-clinic-order-supplies", "Order supplies", wStock,
      "Place orders with suppliers for what is low.", "paid", ["4.A.4.c.3.e.1"], "43-6013.00", paid_reach("43-6013.00"), 5,
      "Reorder rules and supplier catalogues allow near-automatic ordering.", ACTIVE(),
      [LINK("unit-type-business", "purchase order to a supplier", INFO(), flow("money", note="Payment due for goods."), GOODS("Medical consumables delivered to the clinic."))])

    # ============================================================ URBAN HOUSEHOLD (India)
    H = "unit-household-in-urban"
    hces = {r["item_group"]: r for r in rows("mospi_hces_2022_23_statement5.csv")}
    add({"id": H, "name": "Urban household, India", "kind": "unit", "parent": "unit-type-household", "unit_type": "household",
         "industries": ["isic-t"],
         "segment": {"country": "IN", "location": "urban", "life_stage": "any", "proxy_note": "Urban as defined by the Household Consumption Expenditure Survey and Time Use Survey (metro and town are not split in the factsheets). Life stage, household size and culture/region are not split here."},
         "description": "A family or individual living in an urban area of India, as measured by the national consumption and time-use surveys. The household both buys from businesses and does a large amount of unpaid work for its own members.",
         "spending_links": hces_links(hces, "urban"),
         "metrics": {
             "unpaid_domestic_minutes_per_person_per_day": {"value": 125, "unit": "minutes per day, persons aged 6+, urban India", "geo": "IN-urban", "year": 2024, "source": "mospi-tus-2024"},
             "unpaid_caregiving_minutes_per_person_per_day": {"value": 29, "unit": "minutes per day, persons aged 6+, urban India", "geo": "IN-urban", "year": 2024, "source": "mospi-tus-2024"},
             "unpaid_domestic_participation_pct": {"value": 53.9, "unit": "% of persons aged 6+ on a normal day, urban India", "geo": "IN-urban", "year": 2024, "source": "mospi-tus-2024"},
             "unpaid_caregiving_participation_pct": {"value": 24.5, "unit": "% of persons aged 6+ on a normal day, urban India", "geo": "IN-urban", "year": 2024, "source": "mospi-tus-2024"},
             "monthly_per_capita_consumption_expenditure": {"value": 6459, "unit": "INR per person per month (MPCE)", "geo": "IN-urban", "year": 2023, "source": "mospi-hces-2022-23"}},
         "ai_needs": ["A voice-first assistant in local languages for bills, appointments and scheme paperwork.",
                      "Meal planning that works from what is in the kitchen and the budget.",
                      "Reminders and records for family health: symptoms, medicines, follow-ups.",
                      "Time saved on unpaid chores, which fall mostly on women (TUS 2024: 236 minutes a day for women against 24 for men on domestic services nationally)."],
         "sources": ["mospi-hces-2022-23", "mospi-tus-2024", "icatus-2016"]})
    hA, hB, hC, hD, hE = "fn-hh-food-and-meals", "fn-hh-money-management", "fn-hh-family-health", "fn-hh-childcare", "fn-hh-home-upkeep"
    add(fn(hA, "Food and meals", H, "Planning, buying, storing, cooking and serving food for the household.", ["31", "37"]))
    add(fn(hB, "Money management", H, "Budgeting and paying the household's bills.", ["35"]))
    add(fn(hC, "Family health care", H, "Noticing illness, arranging care, giving medicine and paying for it.", ["41", "42", "35"]))
    add(fn(hD, "Childcare", H, "Daily physical care and supervision of children.", ["41"]))
    add(fn(hE, "Home upkeep and laundry", H, "Cleaning the home, disposing of waste and caring for clothes.", ["32", "34"]))
    wMeals, wGro, wBills, wHealth, wChild, wClean, wLaundry = ("wf-hh-prepare-daily-meals", "wf-hh-buy-groceries", "wf-hh-pay-bills", "wf-hh-care-for-sick-member",
        "wf-hh-daily-childcare", "wf-hh-clean-home", "wf-hh-do-laundry")
    add(wf(wMeals, "Prepare the daily meals", hA, "Plan, cook and serve the day's meals.", "unpaid"))
    add(wf(wGro, "Buy groceries", hA, "Decide what to buy, buy it and store it.", "unpaid"))
    add(wf(wBills, "Pay household bills", hB, "Track spending and pay what is due.", "unpaid"))
    add(wf(wHealth, "Care for a sick family member", hC, "From noticing symptoms to the clinic visit, medicine and payment, and back to checking recovery.", "unpaid"))
    add(wf(wChild, "Daily childcare", hD, "Feeding, caring for and watching children.", "unpaid"))
    add(wf(wClean, "Clean the home", hE, "Cleaning rooms and disposing of waste.", "unpaid"))
    add(wf(wLaundry, "Do the laundry", hE, "Wash, dry, iron and fold clothes.", "unpaid"))
    TUSD = lambda: unpaid_reach("domestic"); TUSC = lambda: unpaid_reach("care")
    UPAID = "Unpaid household labour."
    t("task-hh-plan-meals", "Plan the meals", wMeals, "Decide what to cook, using what is at home and the budget.", "unpaid",
      ["4.A.2.b.2.d.2"], "35-2014.00", TUSD(), 4, "Planning from stock, budget and preferences is a good fit for assistants.", ACTIVE(),
      [LINK("task-hh-compare-and-select-groceries", "shopping list", INFO())], icatus=["319"])
    t("task-hh-cook-meals", "Cook the meals", wMeals, "Prepare and cook the food.", "unpaid",
      ["4.A.3.a.2.c.11", "4.A.3.a.2.c.7"], "35-2014.00", TUSD(), 2, "Appliances help; the work is physical and varied.",
      lifecycle("active", None, "Done by hand with household appliances."),
      [LINK("task-hh-serve-and-clean-up", "cooked meal", GOODS("Food for the household."), flow("time_labour", paid=False, note=UPAID))], icatus=["311"])
    t("task-hh-serve-and-clean-up", "Serve the meal and clean up", wMeals, "Serve the food, then wash up and tidy.", "unpaid",
      ["4.A.3.a.1.o.2", "4.A.3.a.1.c.2"], "35-2014.00", TUSD(), 1, "Physical and in the home; little to automate beyond dishwashers.", ACTIVE(),
      [LINK("task-hh-plan-meals", "what was eaten and what is left", INFO())], icatus=["312", "313"])
    t("task-hh-compare-and-select-groceries", "Compare and choose groceries", wGro, "Look at prices and options and decide what to buy.", "unpaid",
      ["4.A.4.c.3.e.6"], "13-1023.00", TUSD(), 4, "Price comparison and list-building are tasks software already does well.", ACTIVE(),
      [LINK("task-hh-store-food", "groceries", GOODS("Food and household supplies.")),
       LINK("unit-type-business", "purchase from a shop or online store", INFO(), flow("money", "proxy", "Household spending on food is the size of this flow.",
            measure={"name": "food_share_of_mpce", "value": 39.17, "unit": "% of monthly per capita consumption expenditure", "geo": "IN-urban", "year": 2023}))], icatus=["371"])
    t("task-hh-store-food", "Store and organise the food", wGro, "Put groceries away, keep track of stock and use what spoils first.", "unpaid",
      ["4.A.4.c.3.a.1"], "35-2014.00", TUSD(), 1, "Physical handling at home.", ACTIVE(),
      [LINK("task-hh-cook-meals", "ingredients", GOODS())], icatus=["314"])
    t("task-hh-track-household-budget", "Track the household budget", wBills, "Keep an eye on income, spending and what is due.", "unpaid",
      ["4.A.1.a.2.c.1"], "43-3031.00", TUSD(), 4, "Categorising spending and forecasting bills suits automation.", ACTIVE(),
      [LINK("task-hh-pay-bill-digital", "bill due", INFO()), LINK("task-hh-pay-clinic-bill", "amount available", INFO()),
       LINK("task-hh-compare-and-select-groceries", "budget limit", INFO())], icatus=["352"])
    t("task-hh-pay-bill-in-person-at-counter", "Pay a bill in person at a counter", wBills, "Travel to an office or counter, queue and pay by cash or cheque.", "unpaid",
      ["4.A.4.c.1.c.4"], "43-3031.00", TUSD(), 5, "Replaced by remote payment; nothing left to automate in the queue itself.",
      lifecycle("obsolete", "2016", "In the urban segment this step is being replaced by app-based payment. PIB reports UPI, launched on 11 April 2016, at 24,162 crore transactions in FY 2025-26; it does not itself say that counters are obsolete, and some counters remain in use.",
                sources=["pib-upi-decade-2026"], replaced_by="task-hh-pay-bill-digital"), icatus=["351"])
    t("task-hh-pay-bill-digital", "Pay a bill from a phone", wBills, "Pay a utility, school or other bill through a payments app or net banking.", "unpaid",
      ["4.A.4.c.1.c.4"], "43-3031.00", TUSD(), 5, "A scripted transaction; recurring bills can be set to pay themselves.",
      lifecycle("improved", "2016", "The same payment, still started by a person, but done from a phone in minutes. UPI launched on 11 April 2016; PIB reports 24,162 crore UPI transactions in FY 2025-26.",
                evidence="cited", sources=["pib-upi-decade-2026"]),
      [LINK("task-hh-track-household-budget", "payment confirmation", INFO()),
       LINK("unit-type-business", "payment to a utility or other biller", flow("money"), INFO())], icatus=["351"])
    t("task-hh-notice-symptoms", "Notice symptoms in a family member", wHealth, "Spot that someone is unwell and judge how serious it looks.", "unpaid",
      ["4.A.1.a.2.e.5"], "31-1122.00", TUSC(), 2, "Trackers and symptom checkers can prompt, but noticing a person's change is mostly human attention.", ACTIVE(),
      [LINK("task-hh-book-clinic-appointment", "symptoms and urgency", INFO())], icatus=["412", "422"])
    t("task-hh-book-clinic-appointment", "Book a clinic appointment", wHealth, "Call or message the clinic and agree a time.", "unpaid",
      ["4.A.2.b.5.c.1"], "43-6013.00", TUSC(), 4, "Online booking and assistants can do the whole exchange.", ACTIVE(),
      [LINK("task-clinic-receive-appointment-request", "appointment request", INFO())], icatus=["426"])
    t("task-hh-accompany-to-clinic", "Accompany the patient to the clinic", wHealth, "Travel with a child or dependent adult and stay for the visit.", "unpaid",
      ["4.A.3.a.4.a.9"], "31-1122.00", TUSC(), 1, "Physical presence and care; only the travel booking can be automated.", ACTIVE(),
      [LINK("task-clinic-collect-patient-details", "the patient and their details", INFO(),
            flow("time_labour", "proxy", "Unpaid caregiving time is the size of this flow; the figure covers all caregiving, not only accompanying.", paid=False,
                 measure={"name": "unpaid_caregiving_minutes_per_person_per_day", "value": 29, "unit": "minutes per day, persons aged 6+, urban India", "geo": "IN-urban", "year": 2024}))],
      icatus=["442", "443"])
    t("task-hh-give-medication-as-prescribed", "Give medication as prescribed", wHealth, "Give the right medicine at the right times and watch for effects.", "unpaid",
      ["4.A.4.a.5.c.2"], "31-1122.00", TUSC(), 3, "Reminders and dispensers help; giving the medicine to a person is physical.", ACTIVE(),
      [LINK("task-hh-notice-symptoms", "how the patient is recovering", INFO())], icatus=["412", "422"])
    t("task-hh-pay-clinic-bill", "Pay the clinic's bill", wHealth, "Pay the invoice after the visit.", "unpaid",
      ["4.A.4.c.1.c.4"], "43-3031.00", TUSD(), 5, "A scripted transaction.", ACTIVE(),
      [LINK("task-clinic-collect-payment", "payment", flow("money", "proxy", "Medical spending is the size of this flow.",
            measure={"name": "medical_share_of_mpce", "value": 5.91, "unit": "% of monthly per capita consumption expenditure", "geo": "IN-urban", "year": 2023}), INFO())], icatus=["351"])
    t("task-hh-feed-and-care-for-child", "Feed and care for a child", wChild, "Feed, wash and dress a child and meet their daily physical needs.", "unpaid",
      ["4.A.4.a.5.i.8"], "39-9011.00", TUSC(), 1, "Hands-on care; there is no useful end-to-end automation.", ACTIVE(),
      [LINK("task-hh-notice-symptoms", "observations about the child's health", INFO())], icatus=["411"])
    t("task-hh-supervise-child", "Supervise a child", wChild, "Keep watch over a child at home or play.", "unpaid",
      ["4.A.1.a.2.f.6"], "39-9011.00", TUSC(), 2, "Monitoring tools exist but supervision is attention and judgement.", ACTIVE(), icatus=["416"])
    t("task-hh-clean-indoors", "Clean the rooms", wClean, "Sweep, mop and wipe the rooms.", "unpaid",
      ["4.A.3.a.1.c.11"], "37-2012.00", TUSD(), 2, "Robot vacuums cover floors only.", ACTIVE(),
      [LINK("task-hh-dispose-of-waste", "waste", GOODS("Dust and rubbish."))], icatus=["321"])
    t("task-hh-dispose-of-waste", "Dispose of waste", wClean, "Sort and put out the household waste.", "unpaid",
      ["4.A.3.a.1.e.7"], "37-2012.00", TUSD(), 2, "Collection routes can be scheduled; carrying and sorting is physical.", ACTIVE(),
      [LINK("unit-type-government", "waste handed to the municipal collection service", GOODS("Household waste."))], icatus=["323"])
    t("task-hh-wash-and-dry-clothes", "Wash and dry clothes", wLaundry, "Wash by hand or machine and hang the clothes to dry.", "unpaid",
      ["4.A.3.a.1.h.2"], "51-6011.00", TUSD(), 3, "Machines do the washing; loading and hanging are manual.", ACTIVE(),
      [LINK("task-hh-iron-and-fold", "dry clothes", GOODS())], icatus=["341", "342"])
    t("task-hh-iron-and-fold", "Iron and fold clothes", wLaundry, "Press and fold the clean clothes.", "unpaid",
      ["4.A.3.a.3.f.5"], "51-6011.00", TUSD(), 2, "Mostly manual.", ACTIVE(), icatus=["343"])

    # ============================================================ other household segments (spending shares only)
    seg_nodes(N)
    return N

# ------------------------------------------------------------------ household spending links
HCES_SERVES = {
    "food total": ["isic-a", "isic-c", "isic-g"],
    "beverages, refreshments, processed food (includes purchased cooked meals)": ["isic-c", "isic-i", "isic-g"],
    "pan, tobacco & intoxicants": ["isic-c", "isic-g"], "fuel and light": ["isic-d"], "education": ["isic-p"],
    "medical": ["isic-q", "isic-c", "isic-g"], "conveyance": ["isic-h", "isic-g", "isic-c"],
    "consumer services excluding conveyance": ["isic-s", "isic-j", "isic-n", "isic-r", "isic-k"],
    "misc. goods, entertainment": ["isic-c", "isic-g", "isic-r"], "rent": ["isic-l"],
    "taxes and cesses": ["unit-type-government"], "clothing, bedding & footwear": ["isic-c", "isic-g"], "durable goods": ["isic-c", "isic-g"]}
def hces_links(hces, which):
    out = []
    for item, serves in HCES_SERVES.items():
        sub = item.startswith("beverages")
        l = {"category": item, "share": float(hces[item][which + "_share_pct"]), "unit": f"% of monthly per capita consumption expenditure, {which} India, 2022-23",
             "serves": serves, "mapping": "approximate", "source": "mospi-hces-2022-23"}
        if sub: l["subtotal_of"] = "food total"
        if item == "taxes and cesses": l["note"] = "A payment to government, not a purchase from an industry."
        out.append(l)
    return out

COICOP = {"CP01": ("Food and non-alcoholic beverages", ["isic-a", "isic-c", "isic-g"]), "CP02": ("Alcoholic beverages, tobacco and narcotics", ["isic-c", "isic-g"]),
          "CP03": ("Clothing and footwear", ["isic-c", "isic-g"]), "CP04": ("Housing, water, electricity, gas and other fuels", ["isic-l", "isic-d", "isic-e", "isic-f"]),
          "CP05": ("Furnishings, household equipment and routine household maintenance", ["isic-c", "isic-g", "isic-s"]), "CP06": ("Health", ["isic-q", "isic-c", "isic-g"]),
          "CP07": ("Transport", ["isic-h", "isic-g", "isic-c"]), "CP08": ("Communications", ["isic-j"]), "CP09": ("Recreation and culture", ["isic-r", "isic-g", "isic-c", "isic-j"]),
          "CP10": ("Education", ["isic-p"]), "CP11": ("Restaurants and hotels", ["isic-i"]), "CP12": ("Miscellaneous goods and services", ["isic-k", "isic-s", "isic-m", "isic-c"])}
def hbs_links(ds, dim, seg, label):
    out = []
    for r in rows(ds):
        if r["segment"] == seg and r["coicop"] in COICOP:
            name, serves = COICOP[r["coicop"]]
            out.append({"category": f"{r['coicop']} {name}", "share": float(r["per_mille"]), "unit": f"per mille of consumption expenditure, EU27, 2020, {label}",
                        "serves": serves, "mapping": "approximate", "source": "eurostat-hbs-str-t22x",
                        "note": "Eurostat flags these estimates as 'e' (estimated); shares may not sum to exactly 1000 because of rounding."})
    return out

def seg_nodes(N):
    P = "unit-type-household"
    def mk(id_, name, seg, desc, links, metrics=None, src=None):
        N[id_] = {"id": id_, "name": name, "kind": "unit", "parent": P, "unit_type": "household", "industries": ["isic-t"], "segment": seg,
                  "description": desc, "spending_links": links, "sources": src or []}
        if metrics: N[id_]["metrics"] = metrics
    hces = {r["item_group"]: r for r in rows("mospi_hces_2022_23_statement5.csv")}
    mk("unit-household-in-rural", "Rural household, India", {"country": "IN", "location": "rural", "life_stage": "any", "proxy_note": "Rural as defined by HCES and TUS; village size and region are not split."},
       "A household in rural India as measured by the national consumption and time-use surveys. Food is a larger share of spending than in urban households.",
       hces_links(hces, "rural"),
       {"unpaid_domestic_minutes_per_person_per_day": {"value": 131, "unit": "minutes per day, persons aged 6+, rural India", "geo": "IN-rural", "year": 2024, "source": "mospi-tus-2024"},
        "unpaid_caregiving_minutes_per_person_per_day": {"value": 30, "unit": "minutes per day, persons aged 6+, rural India", "geo": "IN-rural", "year": 2024, "source": "mospi-tus-2024"},
        "monthly_per_capita_consumption_expenditure": {"value": 3773, "unit": "INR per person per month (MPCE)", "geo": "IN-rural", "year": 2023, "source": "mospi-hces-2022-23"}},
       ["mospi-hces-2022-23", "mospi-tus-2024"])
    px = "Eurostat HBS groups households by the age of the reference person, not by life stage. The label is a proxy."
    mk("unit-household-eu-reference-person-under-30", "Household with reference person under 30, EU", {"country": "EU", "location": "any", "life_stage": "young_adult", "proxy_note": px + " EU27 aggregate."},
       "Households whose reference person is under 30: students living alone or in shared homes, and young couples. Housing takes the largest share.",
       hbs_links("eurostat_hbs_str_t225_EU27_2020.csv", "age", "Y_LT30", "reference person under 30"), None, ["eurostat-hbs-str-t22x"])
    mk("unit-household-eu-reference-person-30-44", "Household with reference person aged 30-44, EU", {"country": "EU", "location": "any", "life_stage": "family_with_kids", "proxy_note": px + " EU27 aggregate."},
       "Households whose reference person is 30 to 44: the age at which many households have young children.",
       hbs_links("eurostat_hbs_str_t225_EU27_2020.csv", "age", "Y30-44", "reference person 30-44"), None, ["eurostat-hbs-str-t22x"])
    mk("unit-household-eu-reference-person-60-plus", "Household with reference person 60 or over, EU", {"country": "EU", "location": "any", "life_stage": "retiree", "proxy_note": px + " EU27 aggregate."},
       "Households whose reference person is 60 or over: mostly retired. Housing and health take larger shares and transport and education smaller ones.",
       hbs_links("eurostat_hbs_str_t225_EU27_2020.csv", "age", "Y_GE60", "reference person 60+"), None, ["eurostat-hbs-str-t22x"])
    mk("unit-household-eu-cities", "Household living in a city, EU", {"country": "EU", "location": "city", "life_stage": "any", "proxy_note": "Eurostat degree of urbanisation DEG1 (cities). EU27 aggregate."},
       "Households in areas classed as cities in the EU degree-of-urbanisation scheme.",
       hbs_links("eurostat_hbs_str_t226_EU27_2020.csv", "deg_urb", "DEG1", "cities"), None, ["eurostat-hbs-str-t22x"])
