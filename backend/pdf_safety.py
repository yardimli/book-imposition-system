"""Allow narrowly identified passive metadata; never execute attachment content."""
import math
import pikepdf

C2PA_WARNING='C2PA provenance metadata accepted. The attachment is omitted from imposed output; its original authenticity information does not certify the generated PDF.'
VIEW_WARNING='PDF opening-view setting accepted and omitted from imposed output. Printed page content is unchanged.'

def passive_view(value,pdf):
    if not isinstance(value,pikepdf.Array) or len(value)<2:return False
    modes={'/Fit':2,'/FitB':2,'/FitH':3,'/FitV':3,'/FitBH':3,'/FitBV':3,'/XYZ':5,'/FitR':6}
    if modes.get(str(value[1]))!=len(value):return False
    page=value[0]
    if page is not None and not any(page.objgen==p.obj.objgen for p in pdf.pages if isinstance(page,pikepdf.Dictionary)):return False
    for coordinate in list(value)[2:]:
        if coordinate is not None:
            try:
                if not math.isfinite(float(coordinate)):return False
            except (TypeError,ValueError):return False
    return True

def inspect_passive_metadata(pdf):
    allowed=set();warnings=[]
    associated=pdf.Root.get('/AF')
    if associated is not None:
        if not isinstance(associated,pikepdf.Array):raise ValueError('Unsupported PDF attachment structure.')
        for spec in associated:
            if not isinstance(spec,pikepdf.Dictionary) or spec.get('/Type')!=pikepdf.Name.Filespec or str(spec.get('/AFRelationship'))!='/C2PA_Manifest':
                raise ValueError('Only C2PA provenance metadata attachments are supported. Remove other attachments before uploading.')
            embedded=spec.get('/EF')
            if not isinstance(embedded,pikepdf.Dictionary) or not embedded:raise ValueError('Invalid C2PA metadata attachment.')
            for key,stream in embedded.items():
                if key not in ('/F','/UF') or not isinstance(stream,pikepdf.Stream) or stream.get('/Type')!=pikepdf.Name.EmbeddedFile or str(stream.get('/Subtype')) not in ('/application/x-c2pa-manifest-store','/application#2Fx-c2pa-manifest-store','/application/c2pa'):
                    raise ValueError('Unsupported C2PA metadata attachment.')
                allowed.add(stream.objgen)
            allowed.add(spec.objgen)
        if len(associated):warnings.append(C2PA_WARNING)
    view=pdf.Root.get('/OpenAction')
    if view is not None:
        if not passive_view(view,pdf):raise ValueError('Active or unsupported PDF opening actions are not supported. Export a static print PDF.')
        warnings.append(VIEW_WARNING)
    for obj in pdf.objects:
        if not isinstance(obj,(pikepdf.Dictionary,pikepdf.Stream)):continue
        if any(k in obj for k in ('/JS','/JavaScript','/AA','/EmbeddedFiles','/RichMediaContent','/XFA')):
            raise ValueError('This PDF contains active actions or attachments. Export a static print PDF first.')
        if any(k in obj for k in ('/AF','/OpenAction')) and obj.objgen!=pdf.Root.objgen:
            raise ValueError('Non-catalog PDF actions or attachments are not supported.')
        if str(obj.get('/S')) in ('/Launch','/JavaScript','/SubmitForm','/ImportData','/GoToR'):
            raise ValueError('Active PDF actions are not supported. Export a static print PDF.')
        if (obj.get('/Type') in (pikepdf.Name.EmbeddedFile,pikepdf.Name.Filespec) and obj.objgen not in allowed) or (isinstance(obj,pikepdf.Stream) and '/F' in obj):
            raise ValueError('Embedded or external file references are not supported.')
    return warnings
