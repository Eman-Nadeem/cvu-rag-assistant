"""Generates the synthetic Crescent Valley University (CVU) helpdesk dataset.
All data is fictional and created for the Module 06 RAG assignment."""
import csv, os
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

OUT = "cvu_dataset"
DOCS = os.path.join(OUT, "documents")
os.makedirs(DOCS, exist_ok=True)
SRC = "Synthetic - CVU Helpdesk assignment dataset"

# (doc_id, filename, category, version, effective_date, access_level, status, title, content)
# content: list of paragraphs for pdf/docx/txt/md, or list of rows for csv
D = []

def add(*a): D.append(a)

# ---------------- ADMISSIONS ----------------
add("ADM-01", "adm_01_undergraduate_admission_policy.pdf", "admissions", "2.0", "2026-01-15", "public", "current",
    "Undergraduate Admission Policy", [
    "Crescent Valley University (CVU) admits undergraduate students twice a year: in the Fall semester (September) and the Spring semester (February).",
    "Admission is merit based. The merit score is calculated as 50% intermediate (HSSC) marks, 40% CVU entry test score and 10% interview score.",
    "Applicants must apply online through the CVU admission portal. Paper applications are not accepted.",
    "The non-refundable application processing fee is PKR 2,500 per program. An applicant may apply to a maximum of three programs.",
    "The first merit list is displayed on the university website within 7 working days after the entry test. Selected candidates must deposit the admission fee within 10 days of the merit list, otherwise the seat is offered to the next candidate.",
    "Candidates with a foreign qualification (O/A Levels, American High School) must obtain an equivalence certificate from IBCC before admission is confirmed."])

add("ADM-02", "adm_02_eligibility_criteria.md", "admissions", "1.3", "2026-01-15", "public", "current",
    "Program Eligibility Criteria", [
    "## BS Software Engineering and BS Computer Science",
    "Minimum 50% marks in FSc Pre-Engineering or ICS. Students with FSc Pre-Medical are eligible only after passing a deficiency course in Mathematics (6 credit hours) in their first year.",
    "## BBA",
    "Minimum 45% marks in intermediate in any group.",
    "## BS English",
    "Minimum 45% marks in intermediate with English as a compulsory subject.",
    "## Doctor of Pharmacy (Pharm-D)",
    "Minimum 60% marks in FSc Pre-Medical. Pharm-D admissions are also subject to Pharmacy Council regulations.",
    "## Entry test",
    "All programs require a minimum entry test score of 40 out of 100. The test has 100 MCQs: English 25, Mathematics or Biology 40, General Knowledge and Analytical Reasoning 35. There is no negative marking."])

add("ADM-03", "adm_03_admission_schedule_fall_2026.csv", "admissions", "1.0", "2026-06-01", "public", "current",
    "Admission Schedule Fall 2026", [
    ["activity", "start_date", "end_date", "notes"],
    ["Online applications open", "2026-06-15", "2026-07-31", "Through CVU admission portal"],
    ["Entry test", "2026-08-05", "2026-08-07", "Held at main campus, Canal Road"],
    ["First merit list", "2026-08-14", "2026-08-14", "Displayed on website"],
    ["Interviews", "2026-08-17", "2026-08-20", "Only for shortlisted candidates"],
    ["Fee submission (first list)", "2026-08-14", "2026-08-24", "10 days from merit list"],
    ["Second merit list", "2026-08-26", "2026-08-26", "Remaining seats only"],
    ["Orientation", "2026-09-07", "2026-09-07", "Attendance compulsory for new students"],
    ["Classes begin", "2026-09-08", "", "Fall 2026 semester"]])

add("ADM-04", "adm_04_required_documents.txt", "admissions", "1.1", "2026-01-15", "public", "current",
    "Documents Required for Admission", [
    "At the time of admission, every selected candidate must submit the following documents to the Admissions Office:",
    "1. Two attested copies of the Matric (SSC) certificate and detailed marks sheet.",
    "2. Two attested copies of the Intermediate (HSSC) certificate and marks sheet. If the result is awaited, a provisional admission is given and the result must be submitted within 30 days of announcement.",
    "3. Copy of the candidate's CNIC or B-Form, and copy of the father's or guardian's CNIC.",
    "4. Four recent passport-size photographs with a blue background.",
    "5. Character certificate from the last institution attended.",
    "6. IBCC equivalence certificate for foreign qualifications.",
    "7. Migration certificate if the candidate studied at another board outside Punjab.",
    "Original documents are only shown for verification and are returned the same day. CVU never keeps original certificates."])

add("ADM-05", "adm_05_transfer_students_policy.docx", "admissions", "1.0", "2025-09-01", "public", "current",
    "Transfer of Credits Policy", [
    "Students from HEC-recognized universities may apply for transfer to CVU at the start of a semester.",
    "A transfer applicant must have completed at least one semester and have a CGPA of 2.5 or above.",
    "Courses may be transferred only if the student obtained at least grade C (2.0) and the course content matches at least 70% of the CVU course outline.",
    "A maximum of 50% of the total credit hours of a degree program can be transferred. The remaining credit hours must be completed at CVU.",
    "Transferred courses appear as 'TR' on the transcript and are not counted in the CVU CGPA.",
    "The credit transfer evaluation fee is PKR 5,000 and is non-refundable."])

# ---------------- FEES ----------------
add("FEE-01", "fee_01_fee_structure_2025.csv", "fees", "1.0", "2025-07-01", "public", "superseded",
    "Fee Structure 2025-26 (SUPERSEDED)", [
    ["program", "admission_fee_pkr", "tuition_per_semester_pkr", "exam_fee_per_semester_pkr"],
    ["BS Software Engineering", "25000", "95000", "5000"],
    ["BS Computer Science", "25000", "95000", "5000"],
    ["BBA", "20000", "80000", "5000"],
    ["BS English", "15000", "60000", "4000"],
    ["Pharm-D", "30000", "130000", "6000"]])

add("FEE-02", "fee_02_fee_structure_2026.csv", "fees", "2.0", "2026-07-01", "public", "current",
    "Fee Structure 2026-27", [
    ["program", "admission_fee_pkr", "tuition_per_semester_pkr", "exam_fee_per_semester_pkr"],
    ["BS Software Engineering", "30000", "105000", "6000"],
    ["BS Computer Science", "30000", "105000", "6000"],
    ["BBA", "25000", "88000", "6000"],
    ["BS English", "18000", "66000", "4500"],
    ["Pharm-D", "35000", "145000", "7000"]])

add("FEE-03", "fee_03_scholarship_policy.pdf", "fees", "3.0", "2026-07-01", "public", "current",
    "Scholarship and Financial Aid Policy", [
    "CVU offers merit scholarships, need-based scholarships and sibling concessions.",
    "Merit scholarship at admission: candidates with 90% or above intermediate marks receive a 50% tuition waiver; 85% to 89.99% receive a 25% tuition waiver.",
    "Continuing merit scholarship: a student must maintain a semester GPA of 3.5 or above to keep the merit scholarship. If the GPA falls below 3.5, the scholarship is suspended for the next semester.",
    "Need-based scholarship: students whose monthly household income is below PKR 80,000 may apply. Applications are reviewed by the Financial Aid Committee and the waiver ranges from 20% to 75% of tuition.",
    "Sibling concession: when two or more siblings study at CVU at the same time, each sibling receives a 10% tuition concession.",
    "A student can receive only one type of scholarship at a time. If eligible for more than one, the higher amount is given.",
    "Scholarships apply to tuition only and never cover admission, exam, hostel or transport fees."])

add("FEE-04", "fee_04_refund_policy.docx", "fees", "2.0", "2026-01-01", "public", "current",
    "Fee Refund Policy", [
    "This policy follows HEC fee refund guidelines.",
    "Full (100%) tuition refund if the student withdraws before the start of classes or within the first 7 days of classes.",
    "50% tuition refund if the student withdraws from day 8 to day 15 of classes.",
    "No refund if the student withdraws after the 15th day of classes.",
    "Admission fee and application processing fee are non-refundable in all cases.",
    "Security deposit (PKR 10,000) is refunded in full on graduation or withdrawal after clearance from the library, hostel and accounts office.",
    "Refund requests are submitted on the Refund Form to the Accounts Office. Refunds are processed within 30 working days through bank transfer only."])

add("FEE-05", "fee_05_late_fee_and_installments.md", "fees", "1.2", "2026-07-01", "public", "current",
    "Late Fee and Installment Rules", [
    "## Fee due date",
    "Semester fee must be paid within 14 days of the start of the semester.",
    "## Late fee fine",
    "A fine of PKR 100 per day is charged after the due date, up to a maximum of PKR 5,000.",
    "If the fee is not paid within 45 days of the start of the semester, the student's enrollment is suspended and the student cannot appear in the mid-term exams.",
    "## Installments",
    "Students may pay the tuition fee in two installments: 60% by the due date and 40% before the mid-term exams. A request must be submitted to the Accounts Office before the due date. Installments are not available for the admission fee."])

# ---------------- EXAMS ----------------
add("EXM-01", "exm_01_examination_rules.pdf", "exams", "2.1", "2026-02-01", "public", "current",
    "Examination Rules", [
    "Each course is assessed as follows: assignments and quizzes 25%, mid-term exam 25%, final exam 50%. Lab courses follow the lab assessment scheme announced by the instructor.",
    "Students must carry their CVU student card and admit card to every exam. Without both, entry into the exam hall is not allowed.",
    "A student arriving more than 15 minutes late will not be allowed to sit the exam.",
    "Mobile phones, smart watches and programmable calculators are not allowed in the exam hall.",
    "A student with less than 75% attendance in a course is not allowed to sit the final exam of that course (see Attendance Policy).",
    "A student who misses an exam for a medical reason may apply for a make-up exam within 3 days, with a medical certificate from a registered doctor. The make-up exam fee is PKR 3,000 per course."])

add("EXM-02", "exm_02_grading_policy.md", "exams", "1.0", "2025-09-01", "public", "current",
    "Grading Policy", [
    "## Grade scale",
    "A: 85-100 (4.00), A-: 80-84 (3.67), B+: 75-79 (3.33), B: 71-74 (3.00), B-: 68-70 (2.67), C+: 64-67 (2.33), C: 61-63 (2.00), C-: 58-60 (1.67), D+: 54-57 (1.33), D: 50-53 (1.00), F: below 50 (0.00).",
    "## Probation",
    "A student whose CGPA falls below 2.0 is placed on academic probation. A student on probation for two consecutive semesters is dropped from the program.",
    "## Course repetition",
    "A student who gets an F must repeat the course. A course with grade C- or D may be repeated to improve the grade; the better grade is counted in the CGPA. A course can be repeated a maximum of two times."])

add("EXM-03", "exm_03_exam_schedule_fall_2026.csv", "exams", "1.0", "2026-09-01", "public", "current",
    "Exam Schedule Fall 2026", [
    ["exam", "start_date", "end_date", "notes"],
    ["Mid-term exams", "2026-10-26", "2026-10-31", "Admit cards issued from 2026-10-19"],
    ["Mid-term result", "2026-11-09", "2026-11-09", "Available on student portal"],
    ["Final exams", "2026-12-21", "2027-01-02", "No exams on 2026-12-25 (Quaid Day)"],
    ["Final result", "2027-01-18", "2027-01-18", "Available on student portal"],
    ["Recheck applications", "2027-01-18", "2027-01-25", "See recheck procedure"]])

add("EXM-04", "exm_04_unfair_means_policy.docx", "exams", "1.1", "2025-09-01", "public", "current",
    "Unfair Means and Plagiarism Policy", [
    "Using unfair means in an exam includes copying, carrying notes or a mobile phone, talking to another student, or impersonation.",
    "First offence: the student receives zero marks in that exam.",
    "Second offence: the student receives an F grade in the course.",
    "Impersonation (someone else taking the exam) results in expulsion from the university.",
    "Plagiarism in assignments and theses is checked using Turnitin. Similarity above 19% for theses is not accepted, and the student must revise and resubmit.",
    "Cases are heard by the Unfair Means Committee. The student may appeal the committee decision to the Vice Chancellor within 7 days."])

add("EXM-05", "exm_05_recheck_procedure.txt", "exams", "1.0", "2026-01-01", "public", "current",
    "Paper Recheck Procedure", [
    "A student who is not satisfied with a final exam result may apply for rechecking within 7 days of the result announcement.",
    "The recheck fee is PKR 1,500 per course and is non-refundable.",
    "Rechecking means checking for totaling mistakes and unmarked questions only. Answers are not re-evaluated.",
    "If an error is found, the corrected result is issued within 15 days.",
    "The student may view the answer sheet in the presence of the course instructor and the Controller of Examinations representative."])

add("EXM-06", "exm_06_paper_setting_guidelines_internal.txt", "exams", "1.0", "2026-03-01", "staff", "current",
    "Paper Setting Guidelines (INTERNAL - Faculty Only)", [
    "INTERNAL DOCUMENT - for faculty members only. Do not share with students.",
    "Each instructor must submit two sets of final exam papers (Set A and Set B) to the Controller of Examinations at least 14 days before the final exams.",
    "Papers must be submitted on the sealed USB provided by the examination department. Email submission is not allowed.",
    "The Controller randomly selects one set 24 hours before the exam. The selected set is printed in the secure printing room.",
    "Each paper must map questions to course learning outcomes (CLOs) and include at least 20% higher-order (analysis or design) questions."])

# ---------------- STUDENT LIFE ----------------
add("STL-01", "stl_01_hostel_rules.pdf", "student_life", "2.0", "2026-07-01", "public", "current",
    "Hostel Rules", [
    "CVU has separate hostels for male and female students. Hostel seats are allotted on a first come, first served basis, with priority to students living more than 50 km from campus.",
    "Hostel gates close at 9:00 PM for the female hostel and 10:30 PM for the male hostel.",
    "Night stay outside the hostel requires written permission from the warden and, for female students, a signed request from the parent or guardian.",
    "Cooking appliances such as heaters and electric stoves are not allowed in rooms.",
    "Visitors are allowed only in the visitors' area from 4:00 PM to 7:00 PM.",
    "Damage to hostel property is charged to the resident. Repeated violation of rules can lead to cancellation of the hostel seat without refund."])

add("STL-02", "stl_02_hostel_and_transport_charges.csv", "student_life", "1.0", "2026-07-01", "public", "current",
    "Hostel and Transport Charges 2026-27", [
    ["service", "type", "charges_pkr", "period"],
    ["Hostel", "4-seater room", "28000", "per semester"],
    ["Hostel", "2-seater room", "45000", "per semester"],
    ["Hostel", "Single room", "65000", "per semester"],
    ["Hostel", "Mess (meals)", "18000", "per month"],
    ["Hostel", "Security deposit", "10000", "one time, refundable"],
    ["Transport", "Within city routes", "22000", "per semester"],
    ["Transport", "Outside city routes", "30000", "per semester"]])

add("STL-03", "stl_03_transport_service.md", "student_life", "1.1", "2026-07-01", "public", "current",
    "Transport Service", [
    "## Routes",
    "CVU runs 12 bus routes covering the city and nearby towns. Route maps are available at the Transport Office.",
    "## Timings",
    "Buses leave pick-up points between 7:00 AM and 7:40 AM and leave the campus at 4:15 PM. On Fridays buses leave the campus at 12:45 PM.",
    "## Bus card",
    "Students must show the transport card when boarding. A lost transport card is replaced for PKR 500.",
    "## Cancellation",
    "Transport service can be cancelled within the first 15 days of the semester with a 50% refund. After 15 days, no refund is given."])

add("STL-04", "stl_04_library_rules.txt", "student_life", "1.0", "2025-09-01", "public", "current",
    "Library Rules", [
    "The central library is open from 8:00 AM to 8:00 PM, Monday to Saturday. During final exams it is open until 10:00 PM.",
    "Undergraduate students can borrow up to 3 books for 14 days. Books can be renewed once if no one else has reserved them.",
    "The late return fine is PKR 20 per book per day.",
    "A lost book must be replaced or the student pays twice the current price of the book.",
    "Students can access digital libraries, including the HEC Digital Library, from the campus network using their CVU login.",
    "Silence must be maintained in reading halls. Group discussion is allowed only in discussion rooms, which can be booked for 2 hours at a time."])

add("STL-05", "stl_05_student_societies.docx", "student_life", "1.0", "2025-09-01", "public", "current",
    "Student Societies Guide", [
    "CVU has 15 registered student societies, including the Computing Society, Debating Society, Sports Society, Dramatics Club and Community Service Society.",
    "Any student with a CGPA of 2.0 or above can join a society. A student can be a member of a maximum of three societies.",
    "Society office bearers (President, Vice President, General Secretary) are elected each Fall semester. A candidate must have a CGPA of 2.5 or above.",
    "Events must be approved by the Directorate of Student Affairs at least 10 days in advance.",
    "Active society members receive a co-curricular certificate at graduation."])

# ---------------- ACADEMIC POLICIES ----------------
add("ACP-01", "acp_01_attendance_policy.pdf", "academic_policies", "3.0", "2026-02-01", "public", "current",
    "Attendance Policy", [
    "Minimum attendance of 75% is required in every course to sit the final exam. (Version 3.0 replaces the earlier 80% rule.)",
    "Attendance is marked at the start of each class. A student arriving more than 10 minutes late is marked absent.",
    "Medical leave is counted only if a medical certificate is submitted to the department within 5 days of returning.",
    "Students with less than 75% attendance receive an 'SA' (Short Attendance) status and must re-register the course in a later semester.",
    "Students can check their attendance on the student portal. Disputes must be reported to the instructor within 7 days."])

add("ACP-02", "acp_02_semester_freeze_policy.docx", "academic_policies", "1.0", "2025-09-01", "public", "current",
    "Semester Freeze Policy", [
    "A student may freeze (temporarily stop) studies for a maximum of two semesters during the whole degree.",
    "A freeze request must be submitted before the mid-term exams of the semester.",
    "The freeze fee is PKR 10,000 per semester. Tuition fee is not charged for a frozen semester.",
    "Freezing is not allowed in the first semester, except for medical reasons approved by the Dean.",
    "The maximum duration to complete a four-year BS degree, including freeze periods, is seven years."])

add("ACP-03", "acp_03_internship_requirement.md", "academic_policies", "1.0", "2026-01-01", "public", "current",
    "Internship Requirement", [
    "## Who must do an internship",
    "All BS students must complete an internship of at least 6 weeks (240 hours) before graduation. It is a non-credit but compulsory requirement.",
    "## When",
    "The internship can be done after completing the 6th semester, usually during the summer break.",
    "## Approval",
    "The internship organization must be approved by the department internship coordinator before the student joins.",
    "## Completion",
    "The student submits an internship report and a completion certificate from the organization within 30 days of finishing the internship. Paid internships are allowed."])

add("ACP-04", "acp_04_degree_completion_requirements.txt", "academic_policies", "1.0", "2025-09-01", "public", "current",
    "Degree Completion Requirements", [
    "To be awarded a BS degree, a student must:",
    "1. Complete at least 130 credit hours (BS Software Engineering and BS Computer Science require 133 credit hours).",
    "2. Have a CGPA of at least 2.0.",
    "3. Pass the Final Year Project (6 credit hours).",
    "4. Complete the compulsory internship.",
    "5. Clear all dues with the accounts office, library and hostel.",
    "The degree is issued at the convocation. A provisional certificate can be obtained before the convocation for PKR 2,000.",
    "A student who wants the degree verified by HEC must first get the degree attested by the CVU Controller of Examinations."])

add("ACP-05", "acp_05_faculty_evaluation_guidelines_internal.docx", "academic_policies", "1.0", "2026-03-01", "staff", "current",
    "Faculty Evaluation Guidelines (INTERNAL - Staff Only)", [
    "INTERNAL DOCUMENT - for staff and management only.",
    "Faculty members are evaluated each semester. The score is: student feedback 30%, peer observation 20%, research output 30%, administrative duties 20%.",
    "A faculty member with an overall score below 60% for two consecutive semesters is placed on a performance improvement plan.",
    "Student feedback results are confidential and are shared only with the faculty member, Head of Department and Dean.",
    "Annual increments are linked to evaluation scores: above 85% receives a 10% increment, 70-85% receives 7%, and 60-69% receives 4%."])

# ---------------- WRITERS ----------------
def write_pdf(path, title, paras):
    st = getSampleStyleSheet()
    story = [Paragraph(title, st["Title"]), Spacer(1, 12)]
    for p in paras:
        story += [Paragraph(p, st["BodyText"]), Spacer(1, 8)]
    SimpleDocTemplate(path, pagesize=A4).build(story)

def write_docx(path, title, paras):
    d = Document(); d.add_heading(title, 1)
    for p in paras: d.add_paragraph(p)
    d.save(path)

def write_txt(path, title, paras):
    with open(path, "w", encoding="utf-8") as f:
        f.write(title.upper() + "\nCrescent Valley University\n\n" + "\n\n".join(paras) + "\n")

def write_md(path, title, paras):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n_Crescent Valley University_\n\n" + "\n\n".join(paras) + "\n")

def write_csv(path, title, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

W = {"pdf": write_pdf, "docx": write_docx, "txt": write_txt, "md": write_md, "csv": write_csv}

meta = [["doc_id", "filename", "title", "category", "file_format", "source", "version",
         "effective_date", "access_level", "status"]]
for doc_id, fn, cat, ver, date, access, status, title, content in D:
    ext = fn.rsplit(".", 1)[1]
    W[ext](os.path.join(DOCS, fn), title, content)
    meta.append([doc_id, fn, title, cat, ext, SRC, ver, date, access, status])

with open(os.path.join(OUT, "metadata.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(meta)

print(len(D), "documents written")
