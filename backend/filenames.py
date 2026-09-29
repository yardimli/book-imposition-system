import re
import unicodedata

def imposed_filename(title):
    title=unicodedata.normalize('NFC',title)
    title=''.join(c for c in title if unicodedata.category(c)[0]!='C')
    title=re.sub(r'[\\/:*?"<>|]','_',title).strip(' .')
    if title.lower().endswith('.pdf'):title=title[:-4].rstrip(' .')
    title=title[:120].rstrip(' .') or 'Book'
    return title+'_BookCoverZone_IMPOSITION.pdf'
