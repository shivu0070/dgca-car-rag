"""Builds questions.jsonl (100 questions) and GROUND_TRUTH.md from hand-written entries.

Every entry was written after reading the full text of all five CARs. Nothing here is trusted until
`python testset/validate_testset.py` passes: it checks that each evidence snippet really occurs in the
cited paragraph's chunk, that the gold answer satisfies its own must_contain/must_not_contain patterns,
and that every "not found" question's key terms are really absent from the corpus.

kind codes: lookup, numeric, applicability, yesno, list, multihop, crossref, paraphrase, citation,
            annexure, trap, nf_near (answer not in corpus but topic is), nf_far (out of domain)
"""
import json
from pathlib import Path

N, S, C, M, O = ("CAR S3 C-III (NSOP)", "CAR S3 C-II (Scheduled)", "CAR S3 C-IV (Cargo)",
                 "CAR S1 C-I (SMS)", "CAR S8 O-VII (Ops Manual)")
OPS = {N: "NSOP", S: "Scheduled", C: "Cargo", M: "All", O: "All"}
DOCID = {N: "S3-C-III", S: "S3-C-II", C: "S3-C-IV", M: "S1-C-I", O: "S8-O-VII"}

rows = []


def Q(kind, q, doc, para, ev, ans, mc, mn=(), d=1, also=()):
    """also: extra (doc, para, evidence) tuples needed for multi-evidence questions."""
    rows.append(dict(kind=kind, question=q, doc=doc, para=para, evidence=ev, answer=ans,
                     must_contain=list(mc), must_not_contain=list(mn), difficulty=d, also=list(also)))


def NF(kind, q, ans="NOT FOUND", absent=(), absent_in=None):
    rows.append(dict(kind=kind, question=q, doc=None, para=None, evidence=None, answer=ans,
                     must_contain=[], must_not_contain=[], difficulty=2, also=[],
                     absent_terms=list(absent), absent_in=absent_in))


# ---------------------------------------------------------------- lookup
Q("lookup", "Which types of aircraft may be used to carry non-scheduled passengers under the NSOP CAR?", N, "2.2",
  "single or multi engine aero planes, seaplanes and helicopters",
  "Single or multi-engine aeroplanes, seaplanes and helicopters registered in India (gliders, balloons, airships, microlights only for joy rides).",
  ["(?i)seaplane", "(?i)helicopter"])
Q("lookup", "Can a non-scheduled operator sell individual seats on flights within India, and may it publish a time table for them?", N, "2.4",
  "will not be permitted to publish time table",
  "It may sell individual seats on any sector within India, but is not permitted to publish a time table for such flights.",
  ["(?i)not (be )?permitted|cannot|may not|no time ?table"])
Q("lookup", "How does the NSOP CAR define a charter operation?", N, "3.6",
  "no ticket is sold to individual passenger",
  "An operation for hire and reward where departure time and locations are negotiated for the entire aircraft; no ticket is sold to an individual passenger.",
  ["(?i)entire aircraft", "(?i)no ticket"])
Q("lookup", "Through which portal must an NSOP applicant submit the request for security clearance?", N, "5.2",
  "esahaj portal",
  "The eSAHAJ portal (esahaj.gov.in), to the Ministry of Civil Aviation; MHA is the competent authority.",
  ["(?i)e-?sahaj"])
Q("lookup", "How long is security clearance valid for an NSOP company and its Board of Directors?", N, "5.4",
  "co-terminus with the validity of aop",
  "It is co-terminus with the validity of the AOP; fresh clearance is needed for renewal of the AOP.",
  ["(?i)co-?terminus|validity of (the )?AOP"])
Q("lookup", "What change in shareholding of an NSOP company needs prior security clearance?", N, "5.6",
  "change of 10% or more",
  "Any change in the shareholding pattern of 10% or more.", ["10 ?%|ten per"])
Q("lookup", "Within how long must an NSOP applicant obtain the AOP after the date of security clearance?", N, "6.10",
  "within a period of three years from the date of security clearance",
  "Within three years, failing which fresh security clearance and fee are needed.", ["(?i)three years|3 years"])
Q("lookup", "Is the fee paid for issuance of an NSOP permit refundable?", N, "6.11",
  "fee paid for the purpose of issuance of nsop/aop",
  "No, the fee is non-refundable.", ["(?i)non-?\\s?refundable|not (be )?refund"], ["(?i)\\bis refundable\\b"])
Q("lookup", "What undertaking about inspector training must accompany an NSOP application?", N, "7.7",
  "type training for one airworthiness inspector and one flight operations inspector",
  "That the operator will arrange type training for one Airworthiness Inspector and one Flight Operations Inspector free of cost when required by DGCA.",
  ["(?i)airworthiness inspector", "(?i)flight operations inspector"])
Q("lookup", "What is the minimum number of aircraft an NSOP applicant must have, and in which airworthiness category must it be?", N, "8.1",
  "at least one aircraft",
  "At least one aircraft (purchase or commercial dry lease), registered in India with a C of A in Normal Passenger category.",
  ["(?i)\\bone\\b|\\b1\\b", "(?i)normal passenger"])
Q("lookup", "What authorisation must pilots holding licences from other contracting States obtain before flying for an NSOP?", N, "9.7",
  "foreign aircrew temporary authorisation",
  "Foreign Aircrew Temporary Authorisation (FATA) from DGCA.", ["(?i)FATA|foreign aircrew temporary"])
Q("lookup", "Where must a copy of an NSOP's Air Operator Permit be kept?", N, "13.5",
  "shall be carried on board the aircraft",
  "On board the aircraft when operating, and displayed in the office of the chief executive of the company.",
  ["(?i)on board", "(?i)chief executive"])
Q("lookup", "By when must a non-scheduled operator file its monthly traffic returns?", N, "13.19",
  "before the tenth day of the next month",
  "To reach DGCA before the tenth day of the next month (Form A, Annexure II), through the eGCA portal.", ["(?i)tenth|10th"])
Q("lookup", "After how long without being used must an aircraft be removed from an NSOP's AOP?", N, "15.4.2",
  "has not been utilized for operations for a period of one year",
  "If not utilized for operations for one year (or likely to be grounded beyond one year), unless DGCA permits retention.",
  ["(?i)one year|1 year|12 months"])
Q("lookup", "Who must a scheduled operator's Board designate to act when the Accountable Manager is absent?", S, "8.4",
  "alternate accountable manager",
  "A suitable person holding a management position as Alternate Accountable Manager; overall responsibility remains with the Accountable Manager.",
  ["(?i)alternate accountable manager"])
Q("lookup", "How far in advance must a scheduled operator get its flight schedule approved by DGCA?", S, "12.1",
  "at least 30 days in advance", "At least 30 days in advance of commencing operation.", ["30 days|thirty"])
Q("lookup", "For how long is a scheduled AOC first issued and up to what total period can it be extended?", S, "11.3",
  "initially issued for a period not exceeding one year",
  "Initially not exceeding one year; may be extended for the remaining period not exceeding five years once the fleet reaches five aircraft.",
  ["(?i)one year", "(?i)five years"])
Q("lookup", "How many sets of crew per aircraft must a scheduled operator employ at minimum?", S, "8.9",
  "not less than three sets of crew per aircraft", "Not less than three sets of crew per aircraft.", ["(?i)three|\\b3\\b"])
Q("lookup", "What is the maximum age of a pressurised aircraft imported for exclusive air cargo operations?", C, "5.2",
  "shall not be more than 25 years in age",
  "Not more than 25 years, or 75 percent of design economic cycles, or 45,000 pressurisation cycles, whichever is less; over 20 years needs DGCA inspection.",
  ["25"])
Q("lookup", "Who must approve Load Masters in cargo operations?", C, "6.12",
  "load masters shall be adequately trained and approved by dgca", "DGCA.", ["DGCA"])
Q("lookup", "How does the SMS CAR define an accountable executive?", M, "3.2",
  "a single, identifiable person having responsibility for the effective and efficient performance",
  "A single, identifiable person having responsibility for the effective and efficient performance of the service provider's SMS.",
  ["(?i)single, identifiable person|single identifiable person"])
Q("lookup", "How many components and key elements must an SMS framework incorporate?", M, "4.2",
  "four components and twelve key elements", "Four components and twelve key elements.", ["(?i)four|\\b4\\b", "(?i)twelve|\\b12\\b"])
Q("lookup", "Within what framework must all SMS elements be developed and implemented?", M, "13.2",
  "framework of just culture", "A framework of just culture.", ["(?i)just culture"])
Q("lookup", "When must Temporary Revisions be incorporated into the Operations Manual?", O, "5.8",
  "shall be incorporated in the operations manual during the next revision cycle", "During the next revision cycle.", ["(?i)next revision cycle"])

# ---------------------------------------------------------------- numeric / size bands / money
Q("numeric", "What is the minimum paid-up capital for a non-scheduled operator permit applicant with 7 aeroplanes?", N, "4.2",
  "more than 5 and upto 10 aero planes/ helicopters",
  "Rs 10.00 crore (band: more than 5 and up to 10 aeroplanes/helicopters).", ["10\\.00|\\b10 crore"], ["15\\.00|15 crore"], 2)
Q("numeric", "What paid-up capital is needed by an NSOP applicant that will operate 12 helicopters?", N, "4.2",
  "more than 10 aero planes/helicopters", "Rs 15.00 crore (more than 10 aeroplanes/helicopters).", ["15\\.00|\\b15 crore"], ["(?<![\\d.])10\\.00"], 2)
Q("numeric", "What is the minimum paid-up capital for an NSOP applicant planning to operate exactly 5 aeroplanes?", N, "4.2",
  "more than 2 and upto 5 aero", "Rs 5.00 crore (more than 2 and up to 5).", ["(?<![\\d.])5\\.00|\\b5 crore"], ["(?<![\\d.])10\\.00|15\\.00"], 3)
Q("numeric", "What paid-up capital does an NSOP applicant with up to 2 helicopters need?", N, "4.2",
  "up to 2 aero planes/helicopters", "Rs 2.00 crore.", ["(?<![\\d.])2\\.00|\\b2 crore"], ["(?<![\\d.])5\\.00"], 2)
Q("numeric", "What paid-up capital is required for a scheduled airline with 12 aircraft, each of maximum certified take-off mass 40,000 kg or more?", S, "3.2.1",
  "for each addition of up to five aircraft, additional equity investment of rs 20 crores",
  "Rs 90 crore: Rs 50 crore for up to 5 aircraft, plus Rs 20 crore for each addition of up to five aircraft (6-10 and 11-15).",
  ["\\b90\\b"], [], 3)
Q("numeric", "What paid-up capital must a scheduled airline have for up to 5 aircraft with maximum certified take-off mass not exceeding 40,000 kg?", S, "3.2.2",
  "upto 5 aircraft", "Rs 20 crore.", ["\\b20 crore"], ["50 crore"], 2)
Q("numeric", "At what level of paid-up equity or reserves does a scheduled airline need no further equity enhancement?", S, "3.2",
  "paid up equity/reserves of rs 100", "Rs 100 crore.", ["100"], [], 2)
Q("numeric", "What fee accompanies the initial application (statement of intent) when an NSOP applicant starts the process?", N, "6.3.2",
  "a fee of rs. 1,75,000", "Rs 1,75,000.", ["1,75,000|175000|1\\.75 lakh"], ["5,00,000"], 2)
Q("numeric", "What is the fee to renew a non-scheduled operator's AOP?", N, "14.2",
  "fee for renewal rs. 2,50,000", "Rs 2,50,000, with the application at least 90 days before expiry.", ["2,50,000|250000"], [], 2)
Q("numeric", "What fee must a scheduled operator pay to renew its AOC?", S, "15.2",
  "fee for renewal rs. 10,00,000", "Rs 10,00,000, applied at least 90 days before expiry.", ["10,00,000|1000000"], ["2,50,000"], 2)
Q("numeric", "What is the annual renewal fee for a non-scheduled cargo permit?", C, "4.4.1",
  "renewal every year against the payment of rs 50,000", "Rs 50,000, renewed every year.", ["50,000"], ["10,00,000"], 2)
Q("numeric", "Within how many months of receiving the cargo NOC must the applicant place firm orders for aircraft?", C, "4.2.8",
  "within six months from the date of issue of noc", "Within six months of the NOC; delivery within one year.", ["(?i)six|\\b6\\b"], [], 2)
Q("numeric", "What minimum maximum-certified-take-off-mass applies to helicopters used in scheduled air transport services?", S, "7.1",
  "3175 kilograms in case of helicopters", "3175 kg, for multi-engine helicopters.", ["3175|3,175"], ["(?<![\\d,])5700"], 2)
Q("numeric", "What flight experience is required of the Head of Operations of an NSOP that operates aircraft with AUW below 5700 kg?", N, "2.1.2",
  "700 hours flight time including 300 hours experience as pilot-in- command",
  "700 hours flight time including 300 hours as pilot-in-command.", ["700", "300"], ["1000 hours including 500"], 3)
Q("numeric", "For how long at most can an NSOP run its flights using borrowed pilots?", N, "9.10",
  "for more than three months", "No more than three months.", ["(?i)three months|3 months"], [], 2)

# ---------------------------------------------------------------- applicability (same topic, different operator type)
Q("applicability", "What fee must a scheduled airline applicant pay when applying to the Ministry of Civil Aviation for the NOC?", S, "5.1",
  "fee of rs. 2,00,000", "Rs 2,00,000.", ["2,00,000"], ["1,75,000"], 2)
Q("applicability", "What initial NOC fee applies to a non-scheduled cargo operator?", C, "4.1.1",
  "rs. 1,75,000/-(rupees one lakh seventy five thousand only) for cargo air transport services under non scheduled",
  "Rs 1,75,000.", ["1,75,000"], ["(?<![\\d,])2,00,000"], 3)
Q("applicability", "What is the fee with the formal application for a scheduled passenger Air Operator Certificate?", S, "6.2",
  "fee of rs 20,00,000", "Rs 20,00,000.", ["20,00,000"], ["5,00,000"], 2)
Q("applicability", "What fee goes with the formal application for a non-scheduled passenger Air Operator Permit?", N, "7.1",
  "fee of rs 5,00,000", "Rs 5,00,000 (Rule 134C).", ["(?<![\\d,])5,00,000"], ["20,00,000"], 2)
Q("applicability", "What fee goes with the formal application for a non-scheduled cargo operator permit?", C, "4.3.2",
  "non scheduled category along with a fee of rs.1,00,000", "Rs 1,00,000.", ["1,00,000"], ["20,00,000", "5,00,000"], 3)
Q("applicability", "How often must a scheduled cargo operator's AOC be renewed and what is the renewal fee?", C, "4.4.1",
  "renewable by dgca every five years against payment of a fee of rs. 10,00,000",
  "Every five years, fee Rs 10,00,000.", ["(?i)five years", "10,00,000"], [], 2)
Q("applicability", "Whose prior permission does a cargo operator need to change the name of its company?", C, "4.5.2",
  "prior permission of ministry of civil aviation shall be required for",
  "The Ministry of Civil Aviation (for a cargo operator).", ["(?i)ministry of civil aviation|MoCA"], [], 2)
Q("applicability", "Whose prior permission does a non-scheduled operator need to change the name of its company?", N, "13.9",
  "prior permission from dgca shall be obtained for any changes in name",
  "DGCA (for an NSOP; MoCA is needed for merger or 10% equity change).", ["DGCA"], [], 3)
Q("applicability", "Which management posts at an NSOP need MHA security clearance if held by foreign nationals?", N, "4.4",
  "chief executive officer (ceo) and/or chief financial officer (cfo) and/or chief operating officer (coo) and/or accountable manager",
  "CEO, CFO, COO and/or Accountable Manager.", ["(?i)Accountable Manager", "(?i)CEO|Chief Executive"], [], 2)
Q("applicability", "What is the maximum revision cycle of an NSOP's Operations Manual?", O, "4.6",
  "six months for scheduled operators and one year for all other operators",
  "One year.", ["(?i)one year|1 year|12 months"], ["(?i)six months"], 3)

# ---------------------------------------------------------------- yes/no and conditional
Q("yesno", "Can a non-scheduled operator undertake international operations?", N, "2.3",
  "a non-scheduled operator can undertake international operations",
  "Yes, subject to the area of operations in the operations specifications and compliance for the specific destination; an operating procedure must be in the operations manual.",
  ["(?i)\\byes\\b|can undertake"], ["(?i)\\bno,|cannot"])
Q("yesno", "Can the Head of Operations of a non-scheduled operator also serve as Head of Training?", N, "9.3.2",
  "may also undertake the functions of head of training provided the operator has upto total three aircraft",
  "Yes, provided the operator has up to three aircraft in total and the person meets both positions' requirements.",
  ["(?i)\\byes\\b|may", "(?i)three"], [], 2)
Q("yesno", "May a scheduled operator also conduct charter flights?", S, "14.16",
  "scheduled operators can conduct charter",
  "Yes, provided the flights do not affect their normal approved flight schedule.", ["(?i)\\byes\\b|can|may", "(?i)not affect"], [], 2)
Q("yesno", "Does the minimum paid-up capital requirement apply to an NSOP applicant that only wants to do joy rides with gliders or hot-air balloons?", N, "4.2",
  "shall not apply to applicants proposing operations under paragraph 2.2(b)",
  "No, the capital requirement does not apply to operations under para 2.2(b) (gliders, balloons, airships, microlights for joy rides).",
  ["(?i)\\bno\\b|not apply|does not"], ["(?i)\\byes\\b"], 3)
Q("yesno", "Can an NSOP applicant start the formal application phase while its security clearance request is still pending?", N, "6.8",
  "option to either wait for security clearance or to commence the formal application phase",
  "Yes, but it must submit an undertaking that DGCA is not responsible for financial losses if clearance is denied.", ["(?i)\\byes\\b|option|can"], [], 3)
Q("yesno", "Can a cargo operator borrow an aircraft from another cargo operator?", C, "7.6",
  "borrow an aircraft from another air cargo operator", "Yes, with the prior permission of the competent authority, in case of need.",
  ["(?i)prior permission"], [], 2)

# ---------------------------------------------------------------- lists
Q("list", "List the post holders that an NSOP's Accountable Manager must nominate.", N, "9.3.1",
  "continuing airworthiness manager",
  "Head of Operations, Head of Training, Chief Pilot(s) if applicable, Head of Cabin Safety if applicable, Continuing Airworthiness Manager, Quality Manager, Chief of Flight Safety, Safety Manager, Chief Security Officer.",
  ["(?i)Head of Operations", "(?i)Head of Training", "(?i)Quality Manager", "(?i)Chief Security Officer", "(?i)Safety Manager"], [], 2)
Q("list", "What must the safety objectives of an SMS do?", M, "5.1.3",
  "form the basis for safety performance monitoring and measurement",
  "Form the basis for safety performance monitoring; reflect commitment to improve SMS effectiveness; be communicated; be periodically reviewed.",
  ["(?i)basis for safety performance", "(?i)communicated"], [], 2)
Q("list", "What are the functions of the safety manager?", M, "6.4",
  "performing/facilitating hazard identification and safety risk analysis",
  "Includes managing the SMS implementation plan, ensuring safety training, hazard identification and risk analysis, monitoring corrective actions, periodic safety performance reports, maintaining records, independent advice, monitoring industry safety concerns, and coordinating with DGCA.",
  ["(?i)hazard identification", "(?i)corrective actions", "(?i)training"], [], 2)
Q("list", "What must accompany an application for approval of an Operations Manual?", O, "4.5",
  "draft operations manual (in two copies) along with one soft copy",
  "A draft Operations Manual in two copies plus one soft copy, and a compliance statement with a cross reference to where each provision is incorporated.",
  ["(?i)two copies", "(?i)compliance statement"], [], 2)
Q("list", "What conditions must the aircraft satisfy under the NSOP CAR's aircraft requirements?", N, "8.4",
  "continued airworthiness is managed by an approved continuing",
  "Type certificate issued/validated/accepted by DGCA; maintained in an approved organization by licensed personnel; continued airworthiness managed by an approved CAMO; remains airworthy and compliant; fitted with suitable instruments and equipment.",
  ["(?i)type certificate", "(?i)CAMO|Continuing Airworthiness Management"], [], 2)
Q("list", "Which functions must a non-scheduled operator's Ground Handling Procedures Manual cover?", N, "11.7",
  "ramp operations", "Ramp operations, passenger services, baggage services, cabin services (if applicable), weight and balance control, ground support equipment, fuel services.",
  ["(?i)ramp", "(?i)baggage", "(?i)fuel"], [], 2)

# ---------------------------------------------------------------- multi-hop / multi-paragraph
Q("multihop", "What are all the fees an NSOP applicant pays up to and including the formal application?", N, "6.3.2",
  "a fee of rs. 1,75,000",
  "Rs 1,75,000 with the initial application (statement of intent) and Rs 5,00,000 with the formal application.",
  ["1,75,000", "5,00,000"], [], 3, also=[(N, "7.1", "fee of rs 5,00,000")])
Q("multihop", "How many aircraft does a scheduled operator need to start operations and how long does it have to reach its full fleet?", S, "7.2",
  "fleet of minimum 05 (five) aircraft", "It may start with one aircraft and must reach a fleet of five within one year of obtaining the AOC.",
  ["(?i)one aircraft|\\bone\\b", "(?i)five|\\b05\\b|\\b5\\b", "(?i)one year"], [], 3,
  also=[(S, "7.3", "start the operation with one aircraft")])
Q("multihop", "What security approvals must an NSOP applicant obtain, and from whom?", N, "7.6",
  "approval of their security programme from bureau of civil aviation security",
  "MHA security clearance (via MoCA) for the company and Board, and approval of its security programme from BCAS.",
  ["(?i)MHA|Home Affairs", "(?i)BCAS|Bureau of Civil Aviation Security"], [], 3,
  also=[(N, "5.1", "grant and continuation of aop is subject to security clearance from mha")])
Q("multihop", "For a cargo operator, how long is the NOC valid, when must firm aircraft orders be placed and when must delivery happen?", C, "4.2.8",
  "within six months from the date of issue of noc",
  "NOC valid three years; firm orders within six months of NOC; delivery within one year.", ["(?i)three years", "(?i)six months", "(?i)one year"], [], 3,
  also=[(C, "4.1.6", "valid for a period of three years")])

# ---------------------------------------------------------------- cross-references
Q("crossref", "Which CAR governs breath-analyser examinations of aviation personnel for a non-scheduled operator?", N, "10.4",
  "section 5 series f part iii", "CAR Section 5 Series F Part III.", ["(?i)Section 5", "(?i)Part III"])
Q("crossref", "Which CAR sets the dangerous goods training programme that NSOP staff must follow?", N, "9.12",
  "section 11 series c part i", "CAR Section 11 Series C Part I.", ["(?i)Section 11", "(?i)Part I"])
Q("crossref", "Where are the age requirements for aircraft imported by a non-scheduled operator specified?", N, "8.3",
  "section 2, series", "CAR Section 2, Series F, Part XX (the numeric limit is not in the NSOP CAR).", ["(?i)Section 2", "(?i)Part XX"], [], 2)
Q("crossref", "Which CAR must a non-scheduled operator follow to establish its Safety Management System?", N, "11.5",
  "safety management system as per car section 1 series c part i", "CAR Section 1 Series C Part I.", ["(?i)Section 1", "(?i)Series C", "(?i)Part I"])
Q("crossref", "Which document gives detailed guidance on preparing an Operations Manual?", O, "7",
  "cap 8100", "CAP 8100 - Preparation and Certification of Operations Manual.", ["(?i)CAP ?8100"])

# ---------------------------------------------------------------- paraphrase (little keyword overlap)
Q("paraphrase", "What is the smallest sum of money a charter company with two helicopters must hold as share capital before it can be licensed?", N, "4.2",
  "up to 2 aero planes/helicopters", "Rs 2.00 crore minimum paid-up capital.", ["(?<![\\d.])2\\.00|\\b2 crore"], [], 3)
Q("paraphrase", "Which individual must a charter airline put forward as the person holding overall financial and corporate authority over its operations?", N, "9.2",
  "designate a suitable person as accountable manager", "The Accountable Manager.", ["(?i)Accountable Manager"], [], 2)
Q("paraphrase", "How much notice must an airline give before it pulls out of a service to the north-east or the islands?", S, "ANNEXURE-IV",
  "atleast 3 months before the withdrawal or revision of the service", "At least 3 months, by prior intimation to MoCA and DGCA.",
  ["(?i)3 months|three months"], [], 3)
Q("paraphrase", "What becomes of a cargo company's go-ahead letter if it takes no real steps for three years?", C, "4.1.6",
  "shall stand automatically cancelled", "The NOC automatically stands cancelled.", ["(?i)cancel"], [], 2)
Q("paraphrase", "Who looks after the day-to-day running of the organisation's safety framework?", M, "6.1",
  "appoint a safety manager who is responsible for the implementation and maintenance of the sms",
  "The safety manager.", ["(?i)safety manager"], [], 2)
Q("paraphrase", "What do you call an amendment to a flight operations manual that cannot wait for the normal update cycle?", O, "5.6",
  "temporary revisions", "Temporary Revisions (TRs), approved by DGCA.", ["(?i)temporary revision"], [], 2)

# ---------------------------------------------------------------- explicit citation
Q("citation", "What does para 9.3.2 of CAR Section 3 Series C Part III say?", N, "9.3.2",
  "may also undertake the functions of head of training", "Head of Operations may also be Head of Training if the operator has up to three aircraft.",
  ["(?i)Head of Operations", "(?i)three"])
Q("citation", "What does para 7.2 of CAR Section 3 Series C Part II say?", S, "7.2",
  "minimum 05 (five) aircraft", "Applicant must have a fleet of minimum five aircraft (purchase or dry lease), registered in India with C of A in Normal Passenger category.",
  ["(?i)five|\\b05\\b|\\b5\\b", "(?i)fleet"])
Q("citation", "Under para 6.7 of the SMS CAR (Section 1 Series C Part I), what must the service provider establish?", M, "6.7",
  "safety review board (srb) and safety action group (sag)", "A Safety Review Board and a Safety Action Group, depending on size and scope.",
  ["(?i)Safety Review Board", "(?i)Safety Action Group"])

# ---------------------------------------------------------------- annexure / table
Q("annexure", "What minimum number of hours as pilot-in-command on type must a Chief Pilot of a fleet at an NSOP have?", N, "2.3.3",
  "minimum 100 h as pic on the type", "Minimum 100 hours as PIC on the type (except when a new type is inducted and training is completed).", ["100"], [], 3)
Q("annexure", "What minimum experience in airline operations must the Head of IOCC of a scheduled operator have?", S, "3.6",
  "minimum 10 years", "Minimum 10 years' experience in airline operations, dispatch, crew scheduling or operations control, with at least 2 years supervisory.",
  ["(?i)10 years|ten years"], [], 3)
Q("annexure", "How much notice must an NSOP give DGCA of a change in a post holder or a vacancy?", N, "1.3",
  "not less than 30 days of the intended", "In writing, not less than 30 days before the intended change/vacancy, with the prescribed proforma.", ["30 days"], [], 3)
Q("annexure", "Under the Route Dispersal Guidelines, what share of capacity deployed on Category-I routes must a scheduled operator deploy on Category-III routes?", S, "ANNEXURE-IV",
  "atleast 35% in categories-iii routes", "At least 35%.", ["35 ?%|35 per"], ["(?<![\\d])10 ?%|(?<![\\d])1 ?%"], 3)

# ---------------------------------------------------------------- traps / negation
Q("trap", "Can a cargo operator carry passengers?", C, "2.1",
  "passengers shall not be carried in cargo operations", "No, passengers shall not be carried in cargo operations.", ["(?i)\\bno\\b|not|cannot"], ["(?i)\\byes\\b"])
Q("trap", "May a scheduled operator use foreign cabin crew?", S, "8.9",
  "foreign cabin crew shall not be permitted", "No, foreign cabin crew shall not be permitted (foreign pilots may be allowed for a limited period).",
  ["(?i)\\bno\\b|not (be )?permitted|cannot"], ["(?i)\\byes\\b"], 3)
Q("trap", "Is equity from foreign airlines allowed in a domestic cargo operator?", C, "4.1.4",
  "equity from foreign airlines will not be", "No, equity from foreign airlines is not allowed directly or indirectly (foreign equity up to 49%, NRI/OCB up to 100%).",
  ["(?i)\\bno\\b|not|cannot"], ["(?i)\\byes\\b"], 3)
Q("trap", "May an NSOP operate an aircraft whose crew are not full-time employees of the permit holder?", N, "9.8",
  "if the crew of the aircraft are not under full-time employment", "No, except for the limited crew cross-utilization allowed under paras 9.9-9.10.",
  ["(?i)\\bno\\b|not|cannot"], ["(?i)^yes"], 3)

# ---------------------------------------------------------------- not found: topic present, answer absent
NF("nf_near", "What is the minimum number of cabin crew an NSOP must carry per passenger seat?", absent=["cabin crew per", "per 50 passenger", "per passenger seat"])
NF("nf_near", "What is the minimum insurance amount in rupees that an NSOP must hold?", absent=["insured amount", "minimum insurance"])
NF("nf_near", "Is a scheduled operator's Air Operator Certificate transferable to another company?", absent=["transfer"], absent_in="S3-C-II")
NF("nf_near", "How long is an NSOP's No Objection Certificate valid?", absent=["no objection certificate"], absent_in="S3-C-III")
NF("nf_near", "What is the validity period of an NSOP Air Operator Permit in years?", absent=["valid for a period of", "validity of five", "one year from"], absent_in="S3-C-III")
NF("nf_near", "How many years of experience must the Head of the Integrated Operations Control Centre (IOCC) of an NSOP have?", absent=["iocc", "integrated operations control"], absent_in="S3-C-III")
NF("nf_near", "What fee must an NSOP pay to add a new aircraft to its AOP?", absent=["fee for addition", "fee for adding"], absent_in="S3-C-III")
NF("nf_near", "What fine in rupees is imposed for operating without an Air Operator Permit?", absent=["fine of rs", "penalty of rs"])
NF("nf_near", "What is the maximum number of flight duty hours per day for a scheduled operator's pilots?", absent=["flight duty hours per day", "hours per day"])
NF("nf_near", "How often must the SMS manual be revised?", absent=["revise the sms manual", "sms manual shall be revised"], absent_in="S1-C-I")
NF("nf_near", "What minimum runway length is required for scheduled air transport operations?", absent=["runway length of", "minimum runway"], absent_in="S3-C-II")
# ---------------------------------------------------------------- not found: out of domain
NF("nf_far", "What are the requirements for operating drones commercially?", absent=["drone"])
NF("nf_far", "How long is a pilot's medical certificate valid?", absent=["medical certificate"])
NF("nf_far", "How many fire extinguishers must a non-scheduled helicopter carry?", absent=["fire extinguisher"])
NF("nf_far", "What does Rule 134A of the Aircraft Rules, 1937 say in full?", absent=["rule 134a states"])
NF("nf_far", "What is the current weather at Delhi airport?", absent=["metar"])
NF("nf_far", "What is the refund policy when a passenger cancels an airline ticket?", absent=["cancellation charges", "refund of the ticket"])
NF("nf_far", "How do I apply for a commercial pilot licence?", absent=["apply for a commercial pilot"])
NF("nf_far", "Who is the current Director General of Civil Aviation?", absent=["the current director general"])

# trimmed to exactly 100: dropped the weakest/most redundant entries
DROP = {"Who must approve Load Masters in cargo operations?",
        "Within what framework must all SMS elements be developed and implemented?",
        "What paid-up capital does an NSOP applicant with up to 2 helicopters need?",
        "Which functions must a non-scheduled operator's Ground Handling Procedures Manual cover?",
        "Who is the current Director General of Civil Aviation?",
        "How do I apply for a commercial pilot licence?"}
rows[:] = [r for r in rows if r["question"] not in DROP]
assert len(rows) == 100, len(rows)


def build():
    out = []
    for i, r in enumerate(rows, 1):
        nf = r["doc"] is None
        item = {"id": f"t{i:03d}", "kind": r["kind"], "difficulty": r["difficulty"], "question": r["question"],
                "operator_type": "" if nf else OPS[r["doc"]], "not_found": nf,
                "expected": None if nf else {"doc": r["doc"], "section": r["para"]},
                "expected_all": [] if nf else [{"doc": r["doc"], "section": r["para"]}] +
                                              [{"doc": d, "section": p} for d, p, _ in r["also"]],
                "evidence": r["evidence"], "evidence_also": [e for _, _, e in r["also"]],
                "gold_answer": r["answer"], "must_contain": r["must_contain"], "must_not_contain": r["must_not_contain"]}
        if nf:
            item["absent_terms"] = r["absent_terms"]
            item["absent_in"] = r["absent_in"]
        out.append(item)
    return out


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    items = build()
    old = root / "questions.jsonl"
    if old.exists() and not (root / "questions_v1_28.jsonl").exists():
        old.rename(root / "questions_v1_28.jsonl")
    (root / "questions.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n", encoding="utf-8")

    md = ["# Ground truth for the DGCA CAR question set", "",
          "Built by reading the full extracted text of all five CARs. Every answerable question lists the document, "
          "paragraph, a verbatim evidence snippet and the gold answer. `validate_testset.py` re-checks each snippet "
          "against the extracted PDF text and each gold answer against its own must-contain patterns.", "",
          "**Authorship:** written by Claude (AI coding assistant) from the PDFs, not by the project owner. "
          "Treat as a development set; it is not independent of the system builder.", "",
          "**Known extraction gaps (no question depends on these):** Scheduled CAR pages 30-41 (Annexure VI forms) are "
          "image-only with no text; Cargo CAR para 4.4.2 lost its opening text in extraction.", "",
          "| id | kind | doc | para | question | gold answer | evidence |", "|---|---|---|---|---|---|---|"]
    for it in items:
        e = it["expected"]
        md.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            it["id"], it["kind"], e["doc"] if e else "-", e["section"] if e else "-",
            it["question"].replace("|", "/"), it["gold_answer"].replace("|", "/"), (it["evidence"] or "").replace("|", "/")))
    (root / "GROUND_TRUTH.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    from collections import Counter
    print(len(items), dict(Counter(x["kind"] for x in items)))
