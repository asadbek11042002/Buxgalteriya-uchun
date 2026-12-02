"""
1C:Бухгалтерия 3.0 — Универсальный обмен данными (XML)
=======================================================
Bu modul bizning tizimdan 1C ga XML formatda ma'lumot eksport qiladi.

Qo'llab-quvvatlanadigan hujjatlar:
  1. Bank operatsiyalari → СписаниеСРасчетногоСчета / ПоступлениеНаРасчетныйСчет
  2. EHF (chiqim) → РеализацияТоваровУслуг
  3. EHF (kirim)  → ПоступлениеТоваровУслуг
"""

import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import date, datetime
import uuid


# ─────────────────────────────────────────
# YORDAMCHI FUNKSIYALAR
# ─────────────────────────────────────────

def yangi_uid():
    """1C uchun unikal identifikator"""
    return str(uuid.uuid4()).upper()

def sana_format(d):
    """1C sana formati: 2024-01-15T00:00:00"""
    if isinstance(d, date):
        return d.strftime('%Y-%m-%dT00:00:00')
    return str(d)

def summa_format(s):
    """1C summa formati: 1500000.00"""
    return f"{float(s or 0):.2f}"

def xml_chiroyli(elem):
    """XML ni chiroyli formatda qaytaradi"""
    rough = ET.tostring(elem, encoding='unicode')
    reparsed = minidom.parseString(rough)
    return reparsed.toprettyxml(indent="  ", encoding=None)


# ─────────────────────────────────────────
# BANK OPERATSIYALARI — 1C XML
# ─────────────────────────────────────────

MAQSAD_VID = {
    # Chiqim turlari (СписаниеСРасчетногоСчета)
    'material_uchun':   'ОплатаПоставщику',
    'subpudrat_uchun':  'ОплатаПоставщику',
    'soliq':            'ПеречислениеНалога',
    'ish_haqi':         'ПеречислениеЗарплаты',
    'boshqa_chiqim':    'ПрочееСписание',
    # Kirim turlari (ПоступлениеНаРасчетныйСчет)
    'avans_kirim':      'ОплатаОтПокупателя',
    'shartnoma_tolovi': 'ОплатаОтПокупателя',
    'boshqa_kirim':     'ПрочееПоступление',
}

def bank_xml_yasash(operatsiyalar, korxona):
    """
    Bank operatsiyalarini 1C XML formatiga o'tkazish.

    1C da ochiladi:
    Банк и касса → Банковские выписки → Загрузить выписку из файла
    """

    root = ET.Element('КоммерческаяИнформация')
    root.set('ВерсияСхемы', '2.09')
    root.set('ДатаФормирования', datetime.now().strftime('%Y-%m-%dT%H:%M:%S'))
    root.set('Источник', 'BuxgalteriyaTizimi')

    for op in operatsiyalar:

        if op.turi == 'chiqim':
            doc = ET.SubElement(root, 'Документ')
            ET.SubElement(doc, 'Ид').text           = yangi_uid()
            ET.SubElement(doc, 'ВидДокумента').text = 'СписаниеСРасчетногоСчета'
            ET.SubElement(doc, 'Номер').text         = str(op.raqam or '')
            ET.SubElement(doc, 'Дата').text          = sana_format(op.sana)
            ET.SubElement(doc, 'ХозяйственнаяОперация').text = MAQSAD_VID.get(op.maqsad, 'ПрочееСписание')

            # Korxona (наша организация)
            org = ET.SubElement(doc, 'Организация')
            ET.SubElement(org, 'Наименование').text  = korxona.nomi or ''
            ET.SubElement(org, 'ИНН').text           = korxona.inn or ''
            ET.SubElement(org, 'НомерСчета').text    = korxona.hisob_raqam or ''
            ET.SubElement(org, 'НаименованиеБанка').text = korxona.bank_nomi or ''
            ET.SubElement(org, 'БИК').text           = korxona.mfo or ''

            # Kontragent
            if op.kontragent:
                kt = ET.SubElement(doc, 'Контрагент')
                ET.SubElement(kt, 'Наименование').text = op.kontragent.nomi or ''
                ET.SubElement(kt, 'ИНН').text          = op.kontragent.inn or ''

            # Summa
            ET.SubElement(doc, 'Сумма').text        = summa_format(op.summa)
            ET.SubElement(doc, 'Валюта').text        = 'UZS'

            # Hisob raqamlari (provodka)
            prov = ET.SubElement(doc, 'Проводка')
            ET.SubElement(prov, 'Дебет').text        = op.dt_hisob or '6010'
            ET.SubElement(prov, 'Кредит').text       = op.kt_hisob or '5110'
            ET.SubElement(prov, 'Сумма').text        = summa_format(op.summa)

            # Izoh
            ET.SubElement(doc, 'Комментарий').text   = op.izoh or op.maqsad or ''

        else:  # kirim
            doc = ET.SubElement(root, 'Документ')
            ET.SubElement(doc, 'Ид').text            = yangi_uid()
            ET.SubElement(doc, 'ВидДокумента').text  = 'ПоступлениеНаРасчетныйСчет'
            ET.SubElement(doc, 'Номер').text          = str(op.raqam or '')
            ET.SubElement(doc, 'Дата').text           = sana_format(op.sana)
            ET.SubElement(doc, 'ХозяйственнаяОперация').text = MAQSAD_VID.get(op.maqsad, 'ПрочееПоступление')

            org = ET.SubElement(doc, 'Организация')
            ET.SubElement(org, 'Наименование').text  = korxona.nomi or ''
            ET.SubElement(org, 'ИНН').text           = korxona.inn or ''
            ET.SubElement(org, 'НомерСчета').text    = korxona.hisob_raqam or ''
            ET.SubElement(org, 'НаименованиеБанка').text = korxona.bank_nomi or ''
            ET.SubElement(org, 'БИК').text           = korxona.mfo or ''

            if op.kontragent:
                kt = ET.SubElement(doc, 'Контрагент')
                ET.SubElement(kt, 'Наименование').text = op.kontragent.nomi or ''
                ET.SubElement(kt, 'ИНН').text          = op.kontragent.inn or ''

            ET.SubElement(doc, 'Сумма').text         = summa_format(op.summa)
            ET.SubElement(doc, 'Валюта').text         = 'UZS'

            prov = ET.SubElement(doc, 'Проводка')
            ET.SubElement(prov, 'Дебет').text         = op.dt_hisob or '5110'
            ET.SubElement(prov, 'Кредит').text        = op.kt_hisob or '6210'
            ET.SubElement(prov, 'Сумма').text         = summa_format(op.summa)

            ET.SubElement(doc, 'Комментарий').text    = op.izoh or op.maqsad or ''

    return xml_chiroyli(root)


# ─────────────────────────────────────────
# EHF CHIQIM → 1C РеализацияТоваровУслуг
# ─────────────────────────────────────────

def ehf_chiqim_xml(ehflar, korxona):
    """
    EHF chiqim (biz yozamiz) → 1C XML

    1C da ochiladi:
    Продажи → Реализация (акты, накладные)
    """

    root = ET.Element('КоммерческаяИнформация')
    root.set('ВерсияСхемы', '2.09')
    root.set('ДатаФормирования', datetime.now().strftime('%Y-%m-%dT%H:%M:%S'))
    root.set('Источник', 'BuxgalteriyaTizimi')

    for e in ehflar:
        if e.turi != 'chiqim':
            continue

        doc = ET.SubElement(root, 'Документ')
        ET.SubElement(doc, 'Ид').text            = yangi_uid()
        ET.SubElement(doc, 'ВидДокумента').text  = 'РеализацияТоваровУслуг'
        ET.SubElement(doc, 'Номер').text          = str(e.raqam or '')
        ET.SubElement(doc, 'Дата').text           = sana_format(e.sana)

        # Korxona
        org = ET.SubElement(doc, 'Организация')
        ET.SubElement(org, 'Наименование').text  = korxona.nomi or ''
        ET.SubElement(org, 'ИНН').text           = korxona.inn or ''

        # Buyurtmachi
        if e.buyurtmachi:
            kt = ET.SubElement(doc, 'Контрагент')
            ET.SubElement(kt, 'Наименование').text = e.buyurtmachi.nomi or ''
            ET.SubElement(kt, 'ИНН').text          = e.buyurtmachi.inn or ''

        # Shartnoma
        if e.shartnoma:
            sh = ET.SubElement(doc, 'Договор')
            ET.SubElement(sh, 'Номер').text = e.shartnoma.raqam or ''
            ET.SubElement(sh, 'Дата').text  = sana_format(e.shartnoma.sana)

        # Xizmat
        tov = ET.SubElement(doc, 'Товары')
        pozitsiya = ET.SubElement(tov, 'Позиция')
        ET.SubElement(pozitsiya, 'Наименование').text  = e.xizmat_nomi or 'Qurilish xizmati'
        ET.SubElement(pozitsiya, 'ЕдиницаИзмерения').text = e.birlik or 'dona'
        ET.SubElement(pozitsiya, 'Количество').text    = summa_format(e.miqdor)
        ET.SubElement(pozitsiya, 'Цена').text          = summa_format(e.narx)
        ET.SubElement(pozitsiya, 'Сумма').text         = summa_format(e.summa_bez_qqs)

        # QQS
        if e.qqs_bor:
            nds = ET.SubElement(pozitsiya, 'НДС')
            ET.SubElement(nds, 'Ставка').text  = f"{int(e.qqs_stavka)}%"
            ET.SubElement(nds, 'Сумма').text   = summa_format(e.qqs_summa)

        # Jami
        ET.SubElement(doc, 'СуммаДокумента').text     = summa_format(e.jami_summa)
        ET.SubElement(doc, 'СуммаНДС').text           = summa_format(e.qqs_summa)

        # Provodka
        prov = ET.SubElement(doc, 'Проводка')
        ET.SubElement(prov, 'Дебет').text   = '4010'
        ET.SubElement(prov, 'Кредит').text  = '9030'
        ET.SubElement(prov, 'Сумма').text   = summa_format(e.jami_summa)

        if e.qqs_bor and e.qqs_summa > 0:
            prov2 = ET.SubElement(doc, 'Проводка')
            ET.SubElement(prov2, 'Дебет').text  = '9030'
            ET.SubElement(prov2, 'Кредит').text = '6410'
            ET.SubElement(prov2, 'Сумма').text  = summa_format(e.qqs_summa)

        ET.SubElement(doc, 'Комментарий').text = e.izoh or ''

    return xml_chiroyli(root)


# ─────────────────────────────────────────
# EHF KIRIM → 1C ПоступлениеТоваровУслуг
# ─────────────────────────────────────────

def ehf_kirim_xml(ehflar, korxona):
    """
    EHF kirim (bizga keldi) → 1C XML

    1C da ochiladi:
    Покупки → Поступление (акты, накладные)
    """

    root = ET.Element('КоммерческаяИнформация')
    root.set('ВерсияСхемы', '2.09')
    root.set('ДатаФормирования', datetime.now().strftime('%Y-%m-%dT%H:%M:%S'))
    root.set('Источник', 'BuxgalteriyaTizimi')

    for e in ehflar:
        if e.turi != 'kirim':
            continue

        doc = ET.SubElement(root, 'Документ')
        ET.SubElement(doc, 'Ид').text            = yangi_uid()
        ET.SubElement(doc, 'ВидДокумента').text  = 'ПоступлениеТоваровУслуг'
        ET.SubElement(doc, 'Номер').text          = str(e.raqam or '')
        ET.SubElement(doc, 'Дата').text           = sana_format(e.sana)

        org = ET.SubElement(doc, 'Организация')
        ET.SubElement(org, 'Наименование').text  = korxona.nomi or ''
        ET.SubElement(org, 'ИНН').text           = korxona.inn or ''

        if e.buyurtmachi:
            kt = ET.SubElement(doc, 'Контрагент')
            ET.SubElement(kt, 'Наименование').text = e.buyurtmachi.nomi or ''
            ET.SubElement(kt, 'ИНН').text          = e.buyurtmachi.inn or ''

        tov = ET.SubElement(doc, 'Товары')
        pozitsiya = ET.SubElement(tov, 'Позиция')
        ET.SubElement(pozitsiya, 'Наименование').text  = e.xizmat_nomi or 'Xizmat'
        ET.SubElement(pozitsiya, 'ЕдиницаИзмерения').text = e.birlik or 'dona'
        ET.SubElement(pozitsiya, 'Количество').text    = summa_format(e.miqdor)
        ET.SubElement(pozitsiya, 'Цена').text          = summa_format(e.narx)
        ET.SubElement(pozitsiya, 'Сумма').text         = summa_format(e.summa_bez_qqs)

        if e.qqs_bor:
            nds = ET.SubElement(pozitsiya, 'НДС')
            ET.SubElement(nds, 'Ставка').text  = f"{int(e.qqs_stavka)}%"
            ET.SubElement(nds, 'Сумма').text   = summa_format(e.qqs_summa)

        ET.SubElement(doc, 'СуммаДокумента').text     = summa_format(e.jami_summa)
        ET.SubElement(doc, 'СуммаНДС').text           = summa_format(e.qqs_summa)

        # Provodka: Дт 2010 / Кт 6010
        prov = ET.SubElement(doc, 'Проводка')
        ET.SubElement(prov, 'Дебет').text   = '2010'
        ET.SubElement(prov, 'Кредит').text  = '6010'
        ET.SubElement(prov, 'Сумма').text   = summa_format(e.summa_bez_qqs)

        # QQS: Дт 4410 / Кт 6010
        if e.qqs_bor and e.qqs_summa > 0:
            prov2 = ET.SubElement(doc, 'Проводка')
            ET.SubElement(prov2, 'Дебет').text  = '4410'
            ET.SubElement(prov2, 'Кредит').text = '6010'
            ET.SubElement(prov2, 'Сумма').text  = summa_format(e.qqs_summa)

        ET.SubElement(doc, 'Комментарий').text = e.izoh or ''

    return xml_chiroyli(root)


# ─────────────────────────────────────────
# KIRIM HUJJATLARI (ВХК) → 1C
# ─────────────────────────────────────────

def kirim_xml(hujjatlar, korxona):
    """
    Kirim hujjatlari (materiallar, xizmatlar, subpudrat) → 1C XML

    1C da ochiladi:
    Покупки → Поступление (акты, накладные)
    """

    root = ET.Element('КоммерческаяИнформация')
    root.set('ВерсияСхемы', '2.09')
    root.set('ДатаФормирования', datetime.now().strftime('%Y-%m-%dT%H:%M:%S'))
    root.set('Источник', 'BuxgalteriyaTizimi')

    tur_nomi = {
        'material':      'ПоступлениеТоваровУслуг',
        'xizmat':        'ПоступлениеТоваровУслуг',
        'subpudrat':     'ПоступлениеТоваровУслуг',
        'asosiy_vosita': 'ПоступлениеОСиНМА',
    }

    for h in hujjatlar:
        doc = ET.SubElement(root, 'Документ')
        ET.SubElement(doc, 'Ид').text            = yangi_uid()
        ET.SubElement(doc, 'ВидДокумента').text  = tur_nomi.get(h.turi, 'ПоступлениеТоваровУслуг')
        ET.SubElement(doc, 'Номер').text          = str(h.raqam or '')
        ET.SubElement(doc, 'Дата').text           = sana_format(h.sana)

        # Korxona
        org = ET.SubElement(doc, 'Организация')
        ET.SubElement(org, 'Наименование').text  = korxona.nomi or ''
        ET.SubElement(org, 'ИНН').text           = korxona.inn or ''

        # Kontragent
        if h.kontragent:
            kt = ET.SubElement(doc, 'Контрагент')
            ET.SubElement(kt, 'Наименование').text = h.kontragent.nomi or ''
            ET.SubElement(kt, 'ИНН').text          = h.kontragent.inn or ''

        # Shartnoma
        if h.shartnoma:
            sh = ET.SubElement(doc, 'Договор')
            ET.SubElement(sh, 'Номер').text = h.shartnoma.raqam or ''
            ET.SubElement(sh, 'Дата').text  = sana_format(h.shartnoma.sana)

        # Pozitsiya
        tov = ET.SubElement(doc, 'Товары')
        poz = ET.SubElement(tov, 'Позиция')
        ET.SubElement(poz, 'Наименование').text = h.izoh or h.turi or 'Tovar/Xizmat'
        ET.SubElement(poz, 'Количество').text   = '1'
        ET.SubElement(poz, 'Цена').text         = summa_format(h.summa_bez_qqs)
        ET.SubElement(poz, 'Сумма').text        = summa_format(h.summa_bez_qqs)

        if h.qqs_bor:
            nds = ET.SubElement(poz, 'НДС')
            ET.SubElement(nds, 'Ставка').text  = f"{int(h.qqs_stavka)}%"
            ET.SubElement(nds, 'Сумма').text   = summa_format(h.qqs_summa)

        ET.SubElement(doc, 'СуммаДокумента').text = summa_format(h.jami_summa)
        ET.SubElement(doc, 'СуммаНДС').text       = summa_format(h.qqs_summa)

        # Provodka: Дт 2010 / Кт 6010
        prov = ET.SubElement(doc, 'Проводка')
        ET.SubElement(prov, 'Дебет').text   = h.dt_hisob or '2010'
        ET.SubElement(prov, 'Кредит').text  = h.kt_hisob or '6010'
        ET.SubElement(prov, 'Сумма').text   = summa_format(h.summa_bez_qqs)

        # QQS: Дт 4410 / Кт 6010
        if h.qqs_bor and h.qqs_summa > 0:
            prov2 = ET.SubElement(doc, 'Проводка')
            ET.SubElement(prov2, 'Дебет').text  = '4410'
            ET.SubElement(prov2, 'Кредит').text = '6010'
            ET.SubElement(prov2, 'Сумма').text  = summa_format(h.qqs_summa)

        ET.SubElement(doc, 'Комментарий').text = h.izoh or ''

    return xml_chiroyli(root)
