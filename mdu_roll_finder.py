import urllib.request
import json
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

BIND_RESULT_URL = "https://result.mdu.ac.in/postexam/Services/PostExamCommonService.asmx/BindResult"
GET_RESULT_URL  = "https://result.mdu.ac.in/postexam/Services/PostExamCommonService.asmx/GetResult"
GET_MARKS_URL   = "https://result.mdu.ac.in/postexam/Services/PostExamCommonService.asmx/GetMarks"

HEADERS = {
    'Content-Type': 'application/json; charset=utf-8',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Origin': 'https://result.mdu.ac.in',
    'Referer': 'https://result.mdu.ac.in/postexam/result.aspx'
}

def check_roll(reg_no, roll_no):
    """Checks if a roll number matches the registration number."""
    payload = json.dumps({
        'RegNo': str(reg_no),
        'rollNo': str(roll_no),
        'resultID': '0',
        'mobNo': '',
        'emaiID': ''
    }).encode('utf-8')
    req = urllib.request.Request(BIND_RESULT_URL, data=payload, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            results = data.get('d', [])
            if results and len(results) > 0:
                return roll_no, results[0]
    except Exception:
        pass
    return roll_no, None

def fetch_full_details(mid):
    """Fetches full candidate details and subject-wise marks using MId."""
    payload = json.dumps({'mid': str(mid)}).encode('utf-8')
    
    # GetResult
    req1 = urllib.request.Request(GET_RESULT_URL, data=payload, headers=HEADERS)
    with urllib.request.urlopen(req1, timeout=10) as resp1:
        res_info = json.loads(resp1.read().decode('utf-8'))['d']
        
    # GetMarks
    req2 = urllib.request.Request(GET_MARKS_URL, data=payload, headers=HEADERS)
    with urllib.request.urlopen(req2, timeout=10) as resp2:
        marks_info = json.loads(resp2.read().decode('utf-8'))['d']
        
    return res_info, marks_info

def generate_html_card(res_info, marks_info, output_file):
    """Generates an HTML result card saved to disk."""
    html_card = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>MDU Result - {res_info.get('NAME', '')}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 25px; color: #333; }}
        .card {{ max-width: 800px; margin: 0 auto; background: #fff; border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); border-top: 5px solid #b30000; overflow: hidden; }}
        .header {{ background: #fafafa; padding: 20px; text-align: center; border-bottom: 1px solid #e2e8f0; }}
        .header h1 {{ margin: 0; font-size: 22px; color: #b30000; }}
        .header h2 {{ margin: 5px 0 0 0; font-size: 14px; color: #64748b; font-weight: normal; }}
        .content {{ padding: 25px; }}
        .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px 24px; background: #f8fafc; padding: 16px; border-radius: 6px; margin-bottom: 20px; }}
        .info-item {{ font-size: 14px; }}
        .label {{ font-weight: 600; color: #64748b; display: inline-block; width: 140px; }}
        .val {{ font-weight: 700; color: #0f172a; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 14px; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ background-color: #f1f5f9; color: #334155; }}
        .fail {{ color: #b91c1c; font-weight: bold; background: #fee2e2; padding: 3px 8px; border-radius: 4px; }}
        .pass {{ color: #15803d; font-weight: bold; background: #dcfce7; padding: 3px 8px; border-radius: 4px; }}
        .summary {{ margin-top: 20px; padding: 15px; border-radius: 6px; background: #fff1f2; border-left: 4px solid #e11d48; }}
        .summary h3 {{ margin: 0 0 6px 0; color: #be123c; }}
    </style>
</head>
<body>
    <div class="card">
        <div class="header">
            <h1>MAHARSHI DAYANAND UNIVERSITY, ROHTAK</h1>
            <h2>Examination Result Card</h2>
        </div>
        <div class="content">
            <div class="info-grid">
                <div class="info-item"><span class="label">Roll Number:</span> <span class="val" style="color: #b30000; font-size: 16px;">{res_info.get('ROLL_NO', '')}</span></div>
                <div class="info-item"><span class="label">Registration No:</span> <span class="val">{res_info.get('REGN_NO', '')}</span></div>
                <div class="info-item"><span class="label">Student Name:</span> <span class="val">{res_info.get('NAME', '')}</span></div>
                <div class="info-item"><span class="label">Father's Name:</span> <span class="val">{res_info.get('F_NAME', '')}</span></div>
                <div class="info-item"><span class="label">Course / Exam:</span> <span class="val">{res_info.get('EXAM', '')}</span></div>
                <div class="info-item"><span class="label">Semester:</span> <span class="val">{res_info.get('Semester', '')}</span></div>
                <div class="info-item"><span class="label">College Code:</span> <span class="val">{res_info.get('COLLEGE', '')}</span></div>
                <div class="info-item"><span class="label">Declaration Date:</span> <span class="val">{res_info.get('Modidate', '')}</span></div>
            </div>

            <h3 style="margin-top: 20px; color: #1e293b;">Subject-wise Marks</h3>
            <table>
                <thead>
                    <tr>
                        <th>Subject Code</th>
                        <th>Theory</th>
                        <th>Sessional</th>
                        <th>Practical</th>
                        <th>Total / Grade</th>
                    </tr>
                </thead>
                <tbody>
    """
    for m in marks_info:
        subj = m.get('Subject1', '').replace(':', '').strip()
        th = m.get('TheoryMarks1', '').strip() or '-'
        sess = m.get('SessionalMarks', '').strip() or '-'
        pr = m.get('PracticalMarks', '').strip() or '-'
        tot = m.get('sub_total', '').strip()
        badge_cls = "fail" if "F" in tot else "pass"
        html_card += f"""
                    <tr>
                        <td><strong>{subj}</strong></td>
                        <td>{th}</td>
                        <td>{sess}</td>
                        <td>{pr}</td>
                        <td><span class="{badge_cls}">{tot}</span></td>
                    </tr>
        """
    html_card += f"""
                </tbody>
            </table>

            <div class="summary">
                <h3>Overall Result: {res_info.get('RESULT', '')}</h3>
                <div>{res_info.get('Reappears', '')}</div>
            </div>
        </div>
    </div>
</body>
</html>
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_card)

def main():
    print("=" * 65)
    print("      MDU Rohtak - Roll Number & Result Finder by Registration No")
    print("=" * 65)

    reg_no = input("Enter Registration Number (e.g. 2xxxxxxx): ").strip()
    if not reg_no:
        print("[-] Registration number cannot be empty!")
        return

    try:
        min_roll = int(input("Enter Min Roll Number (e.g. xxxxxxx): ").strip())
        max_roll = int(input("Enter Max Roll Number (e.g. xxxxxxx): ").strip())
    except ValueError:
        print("[-] Roll numbers must be integers!")
        return

    if min_roll > max_roll:
        min_roll, max_roll = max_roll, min_roll

    target_name = input("Enter Student Name to match (e.g. devil): ").strip()

    total_rolls = max_roll - min_roll + 1
    print(f"\n[*] Registration Number: {reg_no}")
    print(f"[*] Roll Range         : {min_roll} to {max_roll} (Total: {total_rolls})")
    print(f"[*] Target Name        : {target_name or 'Any (First valid match)'}")
    print("[*] Starting fast search...\n")

    start_time = time.time()
    matched_roll = None
    matched_data = None

    # Use ThreadPoolExecutor for fast concurrent scanning
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(check_roll, reg_no, roll): roll for roll in range(min_roll, max_roll + 1)}
        done_count = 0
        for future in as_completed(futures):
            done_count += 1
            roll_no, data = future.result()
            sys.stdout.write(f"\rProgress: [{done_count}/{total_rolls}] roll numbers checked...")
            sys.stdout.flush()

            if data:
                student_name = data.get('StudentName', '')
                if not target_name or (target_name.lower() in student_name.lower()):
                    matched_roll = roll_no
                    matched_data = data
                    # Cancel remaining tasks
                    for f in futures:
                        f.cancel()
                    break

    elapsed = round(time.time() - start_time, 2)
    print("\n")

    if not matched_roll or not matched_data:
        print(f"[-] No matching result found for Reg No {reg_no} in range {min_roll}-{max_roll} (Time: {elapsed}s).")
        return

    mid = matched_data.get('MId')
    print(f"[+] Match found in {elapsed} seconds!")
    print(f"[+] Real Roll Number is: {matched_roll}")
    print(f"[+] Student Name       : {matched_data.get('StudentName')}")
    print(f"[+] Course             : {matched_data.get('Course')}")
    print(f"[+] Session            : {matched_data.get('SessionCode')}")

    # Fetch complete result & marksheet
    print("\n[*] Fetching complete marksheet details...")
    try:
        res_info, marks_info = fetch_full_details(mid)
        print("\n" + "=" * 65)
        print(f"              RESULT DETAILS FOR ROLL NO: {matched_roll}")
        print("=" * 65)
        print(f" Candidate Name   : {res_info.get('NAME', '')}")
        print(f" Father's Name    : {res_info.get('F_NAME', '')}")
        print(f" Registration No  : {res_info.get('REGN_NO', '')}")
        print(f" Roll Number      : {res_info.get('ROLL_NO', '')}")
        print(f" Course / Exam    : {res_info.get('EXAM', '')}")
        print(f" Semester         : {res_info.get('Semester', '')}")
        print(f" College Code     : {res_info.get('COLLEGE', '')}")
        print(f" Overall Result   : {res_info.get('RESULT', '')}")
        if res_info.get('Reappears'):
            print(f" Reappears Details: {res_info.get('Reappears', '')}")
        print(f" Result Date      : {res_info.get('Modidate', '')}")
        print("-" * 65)
        print(f"{'Subject Code':<18} | {'Theory':<8} | {'Sessional':<10} | {'Practical':<10} | {'Grade/Total'}")
        print("-" * 65)
        for m in marks_info:
            subj = m.get('Subject1', '').replace(':', '').strip()
            th = m.get('TheoryMarks1', '').strip() or '-'
            sess = m.get('SessionalMarks', '').strip() or '-'
            pr = m.get('PracticalMarks', '').strip() or '-'
            tot = m.get('sub_total', '').strip()
            print(f"{subj:<18} | {th:<8} | {sess:<10} | {pr:<10} | {tot}")
        print("=" * 65)

        # Save HTML file
        out_file = f"result_{matched_roll}.html"
        generate_html_card(res_info, marks_info, out_file)
        print(f"\n[+] Full Result Card saved locally as: {out_file}")

    except Exception as e:
        print(f"[!] Could not fetch additional marks details: {e}")

if __name__ == "__main__":
    main()
