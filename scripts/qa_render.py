"""Render the current sample job for developer visual inspection."""
from pathlib import Path
import httpx
import pypdfium2 as pdfium

root=Path(__file__).resolve().parents[1]
output=root/'.local'/'qa';output.mkdir(parents=True,exist_ok=True)
with httpx.Client(base_url='http://127.0.0.1:8765',timeout=30) as client:
    projects=client.get('/api/projects').json()
    project=next(p for p in projects if 'sample' in p['name'].lower())
    jobs=client.get(f"/api/projects/{project['id']}/jobs").json()
    job=next(j for j in jobs if j['status']=='complete')
    response=client.get(f"/api/jobs/{job['id']}/file");response.raise_for_status()
    pdf_path=output/'imposed-proof.pdf';pdf_path.write_bytes(response.content)
    calibration=client.get(f"/api/projects/{project['id']}/calibration");calibration.raise_for_status()
    (output/'calibration.pdf').write_bytes(calibration.content)
    print(f"Rendered job {job['id']}: {job['plan']['selected']['nup']}-up, {job['settings']['flip']}-edge, {job['plan']['sheets']} sheets")
for filename in ('imposed-proof','calibration'):
    pdf=pdfium.PdfDocument(output/f'{filename}.pdf')
    for i in range(min(2,len(pdf))):
        page=pdf[i];bitmap=page.render(scale=1.3)
        bitmap.to_pil().save(output/f'{filename}-{i+1}.png')
        bitmap.close();page.close()
    pdf.close()
