import re
import unicodedata

def normalize_filename_text(value):
    """Repair DOS-decoded UTF-8 combining accents after letters, then use NFC.

    Do not guess encodings for entire names: valid multilingual text and literal
    box-drawing symbols must be preserved. Storage IDs and PDF bytes are untouched.
    """
    for code in range(0x300, 0x370):
        mark=chr(code)
        damaged=mark.encode('utf-8').decode('cp437')
        if damaged not in value:continue
        value=re.sub(r'([^\W\d_])'+re.escape(damaged),lambda m:m[1]+mark,value)
    return unicodedata.normalize('NFC',value)

def imposed_filename(title):
    title=normalize_filename_text(title)
    title=''.join(c for c in title if unicodedata.category(c)[0]!='C')
    title=re.sub(r'[\\/:*?"<>|]','_',title).strip(' .')
    if title.lower().endswith('.pdf'):title=title[:-4].rstrip(' .')
    title=title[:120].rstrip(' .') or 'Book'
    return title+'_BookCoverZone_IMPOSITION.pdf'
