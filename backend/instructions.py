def instructions(s,plan):
    tr=s.language=='tr'
    messages=[
        'Gerçek boyutta, %100 ölçekle yazdırın. Fiery kitapçık ve çoklu sayfa düzenini kapatın.' if tr else 'Print at 100% / Actual size. Disable additional Fiery booklet and N-up imposition.',
        (f'Kağıt: {s.sheet_w:g} × {s.sheet_h:g} mm. İstenen takım adedini yazıcıda ayarlayın; harmanlanmış tam PDF takımları yazdırın.' if tr else f'Stock: {s.sheet_w:g} × {s.sheet_h:g} mm. Set the desired quantity at the printer; print collated complete PDF sets.'),
    ]
    if s.workflow in ('multi_up','saddle_two'):messages.append((f'Her tam PDF takımı {plan["book_count"]} kitap üretir.' if tr else f'Each complete PDF set produces {plan["book_count"]} books.'))
    if plan.get("validation_overridden"):messages.insert(0,'Doğrulama geçersiz kılındı: kullanılamaz veya beklenmedik sonuç olasılığı yüksektir. İçerik kesilebilir veya üst üste binebilir. Eksik taşma payı mevcut kaynakla sınırlanır. Ölçekleme uygulanmaz. Üretimden önce fiziksel prova yapın.' if tr else 'Validation overridden: high chance of unusable or unexpected results. Content may be clipped or overlap. Missing bleed is limited to available source artwork. No scaling is applied. Check a physical proof before production.')
    if plan['duplex']:
        edge=('uzun' if plan['driver_flip']=='long' else 'kısa') if tr else plan['driver_flip']
        messages.append(f'Fiery: {edge} kenardan çift taraflı çevirme. Numaralı bir prova ile doğrulayın.' if tr else f'Fiery: {edge}-edge duplex. Verify with a numbered physical proof.')
    else:messages.append('Tek taraflı yazdırın.' if tr else 'Print single-sided.')
    mode={
        'sequential':('Her kopya ve parti için ön yüzü yukarıda, artan sırada tutun. Kesilen yığınları ön görünüme göre soldan sağa, yukarıdan aşağıya birleştirin.','For each copy and batch, keep fronts up in ascending sheet order. Cut and combine piles left-to-right, top-to-bottom in front view.'),
        'multi_up':('Her hücre tam bir kitap kopyasıdır. Kesimden sonra her yığını ayrı tutun; sayfa sırasını koruyun.','Each occupied grid cell makes one complete book. After cutting, keep each pile separate and in sheet order.'),
        'saddle':('Her formayı ayrı tutun. İlk tabaka dışta olacak şekilde iç içe yerleştirin, ortadan katlayın ve tel dikin. Kağıt kalınlığı telafisi uygulanmaz.','Keep signatures separate. Nest sheets with the first sheet outermost, fold at the centre and stitch. No creep compensation is applied.'),
        'saddle_two':('Tabakayı iki kitapçık yığınına kesin: dik sayfalarda yatay, döndürülmüş sayfalarda dikey. Her yığında formaları ayrı tutun; ilk tabaka dışta olacak şekilde iç içe yerleştirin, katlayın ve tel dikin. Kağıt kalınlığı telafisi uygulanmaz.','Cut the sheet into two booklet piles: horizontally for upright pages, vertically for rotated pages. Keep signatures separate in each pile; nest with the first sheet outermost, fold and stitch. No creep compensation is applied.'),
        'repeat':(f'Ön kaynak sayfa {s.repeat_page}, arka kaynak sayfa {s.repeat_back_page}. Seçilen sayfalar eşleşen çift taraflı ızgaralarda tekrarlanır. PDF bir çift taraflı tabaka içerir; baskı adedini yazıcıda ayarlayın.',f'Front source page {s.repeat_page}; back source page {s.repeat_back_page}. Repeat the selected pair on matching duplex grids. The PDF contains one duplex sheet; set the quantity at the printer.')
    }
    messages.append(mode[s.workflow][0 if tr else 1])
    if s.workflow in ('sequential','multi_up'):messages.append('Sondaki dolgu yapraklarını ayırın; tek kalan son sayfanın boş arkasını koruyun.' if tr else 'Remove trailing padding leaves only; retain the blank reverse of an odd final page.')
    if s.center_cross:messages.append('Merkez artısı içeriğin üzerine gelebilir. Artı tabaka merkezinde sabittir; arka yüz kaydırmasını takip etmez.' if tr else 'The centre cross may overlap artwork. It stays fixed at sheet centre and does not follow back-artwork offsets.')
    messages.append('Standart PDF; PDF/X onaylı değildir. Üretimden önce fiziksel prova yapın.' if tr else 'Ordinary PDF, not PDF/X certified. Make a physical proof before production.')
    return messages
