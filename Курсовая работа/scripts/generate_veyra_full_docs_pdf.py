# -*- coding: utf-8 -*-
"""
VEYRA — Генератор полной технической документации в формате PDF.
Создает файл docs/VEYRA_Полное_описание_проекта.pdf.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
os.makedirs(DOCS_DIR, exist_ok=True)
PDF_OUTPUT_PATH = os.path.join(DOCS_DIR, "VEYRA_Полное_описание_проекта.pdf")

# Register TrueType Cyrillic fonts from Windows
def register_fonts():
    font_path = "C:/Windows/Fonts/arial.ttf"
    font_bold_path = "C:/Windows/Fonts/arialbd.ttf"
    font_italic_path = "C:/Windows/Fonts/ariali.ttf"
    
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('Arial', font_path))
    else:
        raise FileNotFoundError("Arial font not found at C:/Windows/Fonts/arial.ttf")
        
    if os.path.exists(font_bold_path):
        pdfmetrics.registerFont(TTFont('Arial-Bold', font_bold_path))
    else:
        pdfmetrics.registerFont(TTFont('Arial-Bold', font_path))
        
    if os.path.exists(font_italic_path):
        pdfmetrics.registerFont(TTFont('Arial-Italic', font_italic_path))
    else:
        pdfmetrics.registerFont(TTFont('Arial-Italic', font_path))

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            if self._pageNumber > 1:
                self.saveState()
                self.setFont("Arial", 8)
                self.setFillColor(colors.HexColor("#64748b"))
                
                # Running Header
                self.drawString(36, 804, "VEYRA — Полная техническая и функциональная документация | Машинное обучение")
                self.setStrokeColor(colors.HexColor("#e2e8f0"))
                self.setLineWidth(0.5)
                self.line(36, 796, 559, 796)
                
                # Running Footer
                self.line(36, 44, 559, 44)
                self.drawString(36, 32, "Проект VEYRA • Оценка кредитного риска физических лиц (Basel II / Basel III)")
                page_str = f"Страница {self._pageNumber} из {num_pages}"
                self.drawRightString(559, 32, page_str)
                self.restoreState()
            super().showPage()
        super().save()

def build_pdf_document():
    register_fonts()
    
    doc = SimpleDocTemplate(
        PDF_OUTPUT_PATH,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Typographic Palette
    title_style = ParagraphStyle(
        'DocTitle',
        fontName='Arial-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#0f172a'),
        alignment=0,
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        fontName='Arial',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#475569'),
        spaceAfter=14
    )
    
    meta_style = ParagraphStyle(
        'MetaStyle',
        fontName='Arial',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#64748b')
    )
    
    h1_style = ParagraphStyle(
        'H1',
        fontName='Arial-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#0f172a'),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'H2',
        fontName='Arial-Bold',
        fontSize=10.5,
        leading=14.5,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    h3_style = ParagraphStyle(
        'H3',
        fontName='Arial-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#334155'),
        spaceBefore=7,
        spaceAfter=3,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'Body',
        fontName='Arial',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=4.5
    )
    
    bullet_style = ParagraphStyle(
        'Bullet',
        fontName='Arial',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#1e293b'),
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2.5
    )
    
    code_style = ParagraphStyle(
        'Code',
        fontName='Arial',
        fontSize=7.5,
        leading=10.5,
        textColor=colors.HexColor('#0f172a')
    )
    
    th_style = ParagraphStyle(
        'TH',
        fontName='Arial-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
        alignment=1
    )
    
    td_style = ParagraphStyle(
        'TD',
        fontName='Arial',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    td_bold = ParagraphStyle(
        'TDBold',
        fontName='Arial-Bold',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#0f172a')
    )

    callout_text = ParagraphStyle(
        'CalloutText',
        fontName='Arial-Italic',
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor('#334155')
    )

    def make_callout(text: str):
        p = Paragraph(f"<b>ПРИМЕЧАНИЕ:</b> {text}", callout_text)
        t = Table([[p]], colWidths=[523])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('LINELEFT', (0,0), (0,0), 3, colors.HexColor('#334155')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return t

    story = []

    # =========================================================================
    # ТИТУЛЬНЫЙ ЛИСТ
    # =========================================================================
    story.append(Paragraph("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", meta_style))
    story.append(Paragraph("КУРСОВАЯ РАБОТА ПО ДИСЦИПЛИНЕ «МАШИННОЕ ОБУЧЕНИЕ»", meta_style))
    story.append(Paragraph("ТЕМА: «ОЦЕНКА КРЕДИТНОГО РИСКА ФИЗИЧЕСКИХ ЛИЦ»", meta_style))
    story.append(Spacer(1, 40))

    story.append(Paragraph("VEYRA", title_style))
    story.append(Paragraph("Полная техническая и функциональная документация", ParagraphStyle(
        'DocSubBig', fontName='Arial-Bold', fontSize=16, leading=20, textColor=colors.HexColor('#1e293b'), spaceAfter=8
    )))
    story.append(Paragraph("Архитектура, машинное обучение, оценка кредитного риска и интеллектуальный ассистент", subtitle_style))
    
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"), spaceAfter=18))

    meta_table_data = [
        [Paragraph("<b>Наименование системы:</b>", td_bold), Paragraph("VEYRA (Аналитическая система оценки кредитного риска)", td_style)],
        [Paragraph("<b>Версия релиза:</b>", td_bold), Paragraph("1.0.0 Production Prototype", td_style)],
        [Paragraph("<b>Дата документации:</b>", td_bold), Paragraph("Ноябрь 2026 года", td_style)],
        [Paragraph("<b>Архитектурный стек:</b>", td_bold), Paragraph("Python 3.13, FastAPI, CatBoost 1.2, Scikit-Learn 1.8, SHAP 0.54, SQLite (WAL), React 18, Vite 6, Three.js", td_style)],
        [Paragraph("<b>Ключевой датасет:</b>", td_bold), Paragraph("UCI Default of Credit Card Clients (30 000 заёмщиков, 29 информативных признаков)", td_style)],
        [Paragraph("<b>Базовая ML-модель:</b>", td_bold), Paragraph("CatBoostClassifier (ROC-AUC = 0.7782, Recall = 62.09%, F1 = 0.5314)", td_style)],
        [Paragraph("<b>Стандарты риска:</b>", td_bold), Paragraph("Basel II / Basel III (сегментация PD, взвешивание классов, стресс-индикаторы)", td_style)],
    ]
    meta_table = Table(meta_table_data, colWidths=[150, 373])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(meta_table)

    story.append(Spacer(1, 50))
    story.append(Paragraph("<b>Аннотация документа:</b> Настоящий документ представляет собой исчерпывающее техническое и функциональное руководство по банковской аналитической системе VEYRA. Документация строго базируется на фактически реализованной кодовой базе проекта и охватывает полный жизненный цикл: от структуры исходного датасета и математического аппарата градиентного бустинга до устройства локального RAG-движка, схемы SQLite базы данных, спецификации REST API и архитектуры реактивного веб-интерфейса.", body_style))

    story.append(PageBreak())

    # =========================================================================
    # СОДЕРЖАНИЕ (TABLE OF CONTENTS)
    # =========================================================================
    story.append(Paragraph("ОГЛАВЛЕНИЕ ДОКУМЕНТАЦИИ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=10))

    toc_items = [
        ("ЧАСТЬ 1. ОБЩАЯ ИНФОРМАЦИЯ О ПРОЕКТЕ VEYRA", "3"),
        ("  1.1. Назначение системы и решаемая проблематика", "3"),
        ("  1.2. Обоснование применения машинного обучения в оценке кредитного риска", "3"),
        ("  1.3. Цели и задачи курсовой работы", "3"),
        ("  1.4. Целевая аудитория и роли пользователей", "3"),
        ("  1.5. Отличие VEYRA от традиционных кредитных калькуляторов", "4"),
        ("ЧАСТЬ 2. АРХИТЕКТУРА И СТРУКТУРА СИСТЕМЫ", "4"),
        ("  2.1. Трехуровневая архитектурная модель", "4"),
        ("  2.2. Архитектурная схема компонентов и потоков данных", "4"),
        ("  2.3. Взаимодействие модулей в процессе скоринга", "5"),
        ("ЧАСТЬ 3. ПОДРОБНОЕ ОПИСАНИЕ РАЗДЕЛОВ ВЕБ-ИНТЕРФЕЙСА", "5"),
        ("  3.1. Главный экран (Hero Section & Кинетический 3D-куб)", "5"),
        ("  3.2. Раздел «Обзор и аналитика» (Dashboard портфеля)", "6"),
        ("  3.3. Раздел «Оценка заёмщика» (Индивидуальный и пакетный скоринг)", "6"),
        ("  3.4. Пример полного процесса оценки условного заёмщика", "7"),
        ("  3.5. Раздел «ML-модели» (Сравнительный аудит алгоритмов)", "8"),
        ("  3.6. Раздел «AI-ассистент» (Диалоговый консультант)", "8"),
        ("  3.7. Раздел «История» (Журнал скоринговых событий и аудит)", "9"),
        ("  3.8. Раздел «База знаний (RAG)» и раздел «Настройки»", "9"),
        ("ЧАСТЬ 4. МОДЕЛИ МАШИННОГО ОБУЧЕНИЯ И АЛГОРИТМЫ", "10"),
        ("  4.1. CatBoostClassifier (Основная модель градиентного бустинга)", "10"),
        ("  4.2. Random Forest Classifier (Ансамбль решающих деревьев)", "11"),
        ("  4.3. Logistic Regression (Классический линейный бенчмарк)", "11"),
        ("  4.4. SHAP TreeExplainer как инструмент XAI-интерпретации", "11"),
        ("ЧАСТЬ 5. ДАТАСЕТ И ИНЖИНИРИНГ ПРИЗНАКОВ (FEATURE ENGINEERING)", "12"),
        ("  5.1. Паспорт эталонного датасета UCI Default of Credit Card Clients", "12"),
        ("  5.2. Сконструированные финансовые признаки (+6 метрик)", "12"),
        ("  5.3. Предобработка, масштабирование и исключение утечки данных (Data Leakage)", "13"),
        ("ЧАСТЬ 6. ПАЙПЛАЙН ОБУЧЕНИЯ И СЕРИАЛИЗАЦИЯ МОДЕЛЕЙ", "13"),
        ("ЧАСТЬ 7. МЕТРИКИ КАЧЕСТВА И СРАВНИТЕЛЬНЫЙ АНАЛИЗ", "14"),
        ("  7.1. Сводная таблица метрик качества на тестовой выборке (6 000 заёмщиков)", "14"),
        ("  7.2. Анализ матриц ошибок (Confusion Matrices) и асимметрии потерь", "14"),
        ("ЧАСТЬ 8. МЕТОДОЛОГИЯ ОЦЕНКИ КРЕДИТНОГО РИСКА И ЗОНЫ ПРИНЯТИЯ РЕШЕНИЙ", "15"),
        ("ЧАСТЬ 9. ОБЪЯСНИМЫЙ ИИ (XAI) И ТЕХНОЛОГИЯ SHAP", "16"),
        ("ЧАСТЬ 10. AI-АССИСТЕНТ И ИНТЕГРАЦИЯ С OLLAMA", "17"),
        ("ЧАСТЬ 11. БАЗА ЗНАНИЙ И ТЕХНОЛОГИЯ RAG", "18"),
        ("ЧАСТЬ 12. АРХИТЕКТУРА БАЗЫ ДАННЫХ SQLITE (WAL)", "19"),
        ("ЧАСТЬ 13. СПЕЦИФИКАЦИЯ ПРОГРАММНОГО ИНТЕРФЕЙСА (REST API)", "20"),
        ("ЧАСТЬ 14. СВОДНЫЙ ТЕХНОЛОГИЧЕСКИЙ СТЕК", "21"),
        ("ЧАСТЬ 15. РУКОВОДСТВО ПО УСТАНОВКЕ И ЗАПУСКУ СИСТЕМЫ", "22"),
        ("ЧАСТЬ 16. ТЕСТИРОВАНИЕ И АКАДЕМИЧЕСКИЕ ОГРАНИЧЕНИЯ", "23"),
        ("ЧАСТЬ 17. ЗАКЛЮЧЕНИЕ И БИБЛИОГРАФИЧЕСКИЙ СПИСОК", "24"),
    ]

    toc_table_data = []
    for title, page in toc_items:
        if title.startswith("ЧАСТЬ"):
            toc_table_data.append([Paragraph(f"<b>{title}</b>", td_bold), Paragraph(f"<b>{page}</b>", ParagraphStyle('TP', fontName='Arial-Bold', fontSize=8, alignment=2))])
        else:
            toc_table_data.append([Paragraph(f"&nbsp;&nbsp;{title}", td_style), Paragraph(page, ParagraphStyle('TP2', fontName='Arial', fontSize=7.5, alignment=2))])

    toc_table = Table(toc_table_data, colWidths=[470, 53])
    toc_table.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.3, colors.HexColor('#f1f5f9')),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('LEFTPADDING', (0,0), (-1,-1), 2),
        ('RIGHTPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(toc_table)
    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 1. ОБЩАЯ ИНФОРМАЦИЯ О ПРОЕКТЕ VEYRA
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 1. ОБЩАЯ ИНФОРМАЦИЯ О ПРОЕКТЕ VEYRA", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("1.1. Назначение системы и решаемая проблематика", h2_style))
    story.append(Paragraph("<b>VEYRA</b> — это программный аналитический комплекс класса <i>Decision Support System (DSS)</i>, спроектированный для интеллектуальной оценки кредитного риска физических лиц при потребительском и карточном кредитовании. В основу системы заложены математические алгоритмы машинного обучения, концепция объяснимого искусственного интеллекта (<b>Explainable AI, XAI</b>) и методологические принципы соглашений Базельского комитета по банковскому надзору (<b>Basel II / Basel III</b>).", body_style))
    story.append(Paragraph("В традиционном банковском кредитовании ключевой проблемой является высокая асимметрия информации между кредитором и заёмщиком. Неправильная оценка платёжеспособности приводит либо к возникновению просроченной безнадёжной задолженности (ошибка II рода, False Negative), либо к необоснованным отказам добросовестным клиентам с потерей процентного дохода (ошибка I рода, False Positive). Система VEYRA решает задачу высокоточной многофакторной бинарной классификации дефолта, позволяя мгновенно определять вероятность неисполнения кредитных обязательств заёмщиком на горизонте одного месяца.", body_style))

    story.append(Paragraph("1.2. Обоснование применения машинного обучения", h2_style))
    story.append(Paragraph("Традиционные подходы к кредитному скорингу десятилетиями опирались на экспертные эвристические балльные карты или простые линейные модели (логистическая регрессия). Однако кредитные профили современных заёмщиков обладают сложной структурой:", body_style))
    story.append(Paragraph("• <b>Нелинейные взаимосвязи:</b> зависимость дефолта от коэффициента утилизации кредитного лимита или динамики выставленных счетов имеет ярко выраженный нелинейный характер с пороговыми эффектами.", bullet_style))
    story.append(Paragraph("• <b>Кросс-факторные взаимодействия:</b> комбинация незначительной задержки платежа с резким ростом суммы долга несёт в разы больший риск, чем каждый из этих факторов по отдельности.", bullet_style))
    story.append(Paragraph("• <b>Дисбаланс классов:</b> в реальных кредитных выборках доля дефолтов обычно составляет 15–25%, что требует адаптивных функций потерь и взвешивания ошибок, недоступных простым статистическим методам.", bullet_style))
    story.append(Paragraph("Современный градиентный бустинг над решающими деревьями (в частности, алгоритм CatBoost) превосходит классические подходы по дискриминирующей силе (ROC-AUC), обеспечивая прирост точности ранжирования на 5–10 процентных пунктов.", body_style))

    story.append(Paragraph("1.3. Цели и задачи курсовой работы", h2_style))
    story.append(Paragraph("<b>Цель работы:</b> разработка и программная реализация законченной банковской веб-системы оценки кредитного риска физических лиц, сочетающей высокую прогностическую силу ансамблевых алгоритмов машинного обучения, полную локальную интерпретируемость каждого принятого решения через значения Шепли (SHAP) и диалогового финансового AI-ассистента на базе RAG.", body_style))
    story.append(Paragraph("Для достижения поставленной цели решены следующие <b>задачи</b>:", body_style))
    story.append(Paragraph("1. Исследование предметной области кредитного скоринга, регуляторных стандартов Basel II/III и методов Explainable AI.", bullet_style))
    story.append(Paragraph("2. Разведочный анализ данных (EDA) и предобработка эталонного датасета UCI Default of Credit Card Clients (30 000 записей).", bullet_style))
    story.append(Paragraph("3. Проектирование и генерация признакового пространства (Feature Engineering, +6 финансовых индикаторов).", bullet_style))
    story.append(Paragraph("4. Обучение, подбор гиперпараметров и сравнительный анализ трех алгоритмов: CatBoost, Random Forest, Logistic Regression.", bullet_style))
    story.append(Paragraph("5. Интеграция алгоритма SHAP TreeExplainer для математической декомпозиции факторов риска в реальном времени.", bullet_style))
    story.append(Paragraph("6. Разработка серверного ядра REST API на FastAPI и реляционного хранилища SQLite в режиме Write-Ahead Logging.", bullet_style))
    story.append(Paragraph("7. Создание подсистемы RAG (векторный поиск по документам) и клиента к локальным языковым моделям Ollama.", bullet_style))
    story.append(Paragraph("8. Проектирование премиального пользовательского интерфейса Dark Financial Dashboard на базе React 18, Vite и Three.js.", bullet_style))

    story.append(Paragraph("1.4. Целевая аудитория и роли", h2_style))
    story.append(Paragraph("Система VEYRA ориентирована на следующие группы профессиональных пользователей:", body_style))
    story.append(Paragraph("• <b>Кредитные андеррайтеры:</b> ручная углублённая экспертиза заявок средней и высокой зоны риска с опорой на SHAP-факторы.", bullet_style))
    story.append(Paragraph("• <b>Риск-менеджеры и методологи:</b> мониторинг портфельной концентрации риска, настройка порогов отсечения, аудит точности моделей.", bullet_style))
    story.append(Paragraph("• <b>Специалисты по массовому кредитованию:</b> пакетная оценка сотен заёмщиков через CSV-реестры в один клик.", bullet_style))

    story.append(Paragraph("1.5. Отличие VEYRA от кредитного калькулятора", h2_style))
    story.append(Paragraph("В отличие от элементарных калькуляторов кредитоспособности, использующих фиксированные формулы отношения платежа к доходу (DTI), VEYRA:", body_style))
    story.append(Paragraph("1. Оперирует <b>вероятностью дефолта (Probability of Default, PD)</b>, калиброванной на 30 000 реальных банковских историй.", bullet_style))
    story.append(Paragraph("2. Глубоко анализирует <b>динамику 6-месячной платёжной дисциплины</b> (задержки, прирост долга, коэффициент утилизации).", bullet_style))
    story.append(Paragraph("3. Генерирует <b>персональное объяснение решения</b>: специалист точно видит, какие именно 3–5 факторов сформировали негативный или позитивный скор.", bullet_style))
    story.append(Paragraph("4. Включает <b>финансового AI-консультанта</b>, знающего контекст заявки и регуляторные нормативы Базельского комитета.", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 2. АРХИТЕКТУРА И СТРУКТУРА СИСТЕМЫ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 2. АРХИТЕКТУРА И СТРУКТУРА СИСТЕМЫ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("2.1. Трехуровневая архитектурная модель", h2_style))
    story.append(Paragraph("Архитектура VEYRA построена по модульному принципу без использования избыточных распределённых микросервисов, что обеспечивает высокую производительность, минимальную задержку инференса (&lt; 2 мс) и полную автономность развёртывания:", body_style))
    story.append(Paragraph("• <b>Уровень представления (Presentation Layer):</b> Single Page Application (SPA) на React 18, Vite 6, Tailwind CSS и Three.js. Отрисовывает графики портфеля Recharts, форму ручного ввода, таблицы пакетной обработки и кинетический 3D-объект.", bullet_style))
    story.append(Paragraph("• <b>Сервисный уровень (Application / API Layer):</b> асинхронный сервер FastAPI (Uvicorn, Python 3.13). Содержит модули Feature Engineering, Scorer Engine, SHAP Explainer, RAG Engine и Ollama Client Bridge.", bullet_style))
    story.append(Paragraph("• <b>Уровень данных и артефактов (Data & Persistence Layer):</b> встроенная реляционная СУБД SQLite 3 в режиме WAL (Write-Ahead Logging), сериализованные ML-модели (.cbm, .joblib), предрассчитанные JSON-метрики и корпус документов базы знаний (PDF, DOCX, TXT).", bullet_style))

    story.append(Paragraph("2.2. Архитектурная схема компонентов", h2_style))
    
    arch_schema_text = """
+---------------------------------------------------------------------------------------------------+
|                                 КЛИЕНТСКИЙ УРОВЕНЬ (REACT 18 SPA)                                 |
| [Главная / 3D Hero]  [Dashboard аналитики]  [Скоринг (Ручной / CSV)]  [ML-Модели]  [AI-Чат] [RAG]  |
+---------------------------------------------------------------------------------------------------+
                                                  |  HTTP REST / JSON / Multipart
                                                  v
+---------------------------------------------------------------------------------------------------+
|                                     БЭКЕНД: FASTAPI (PYTHON 3.13)                                 |
|                                                                                                   |
|  [API Router: /api/...]                                                                           |
|       |                                                                                           |
|       +---> [Feature Engineering Engine]  ==>  Конструирование +6 признаков из 23 сырых           |
|       |                                                                                           |
|       +---> [CreditRiskScorer Engine]    ==>  Инференс CatBoost / Random Forest / LogReg          |
|       |                                                                                           |
|       +---> [SHAP TreeExplainer]         ==>  Мгновенный расчет вектора вкладов признаков         |
|       |                                                                                           |
|       +---> [RAG Vector Engine]          ==>  Чанкинг + TF-IDF Vectorizer + Cosine Similarity     |
|       |                                                                                           |
|       +---> [Ollama Service Bridge]      ==>  LLM (Qwen2.5 / Ministral) / VEYRA Expert Engine     |
+---------------------------------------------------------------------------------------------------+
              |                                        |                                |
              v                                        v                                v
+--------------------------+     +-----------------------------+     +------------------------------+
|     БАЗА ДАННЫХ SQLITE   |     |    СЕРИАЛИЗОВАННЫЕ МОДЕЛИ   |     |    КОРПУС ЗНАНИЙ (RAG DOCS)  |
| - evaluations (заявки)   |     | - catboost_model.cbm/.joblib|     | - basel_regulations.txt      |
| - documents (файлы)      |     | - rf_model.joblib           |     | - ml_scoring_guide.txt       |
| - document_chunks (текст)|     | - logreg_model.joblib       |     | - shap_interpretability.txt  |
| - settings (пороги/URL)  |     | - preprocessor.joblib       |     | - Coursework_Guide.pdf       |
+--------------------------+     +-----------------------------+     +------------------------------+
    """
    story.append(Paragraph(f"<pre>{arch_schema_text}</pre>", code_style))

    story.append(Paragraph("2.3. Взаимодействие модулей в процессе скоринга", h2_style))
    story.append(Paragraph("1. Пользователь передаёт параметры заявки (23 атрибута) через интерфейс или CSV-файл на эндпоинт <code>POST /api/scoring/predict</code>.", body_style))
    story.append(Paragraph("2. Метод <code>scorer.prepare_input()</code> вычисляет 6 производных финансовых показателей и приводит вектор к каноническому виду из 29 признаков.", body_style))
    story.append(Paragraph("3. Модель (по умолчанию <b>CatBoostClassifier</b>) рассчитывает сырую вероятность дефолта $P(Default=1)$.", body_style))
    story.append(Paragraph("4. Модуль <code>shap_explainer</code> параллельно рассчитывает точный вклад каждого признака в логарифм шансов.", body_style))
    story.append(Paragraph("5. Сравнивая вероятность с порогами из таблицы <code>settings</code>, система классифицирует риск (Низкий / Средний / Высокий).", body_style))
    story.append(Paragraph("6. В транзакции SQLite сохраняются полные входные параметры, вероятность, категория, вектор SHAP и сформированные рекомендации.", body_style))
    story.append(Paragraph("7. Клиент получает структурированный JSON-ответ для мгновенного отображения в интерфейсе.", body_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 3. ПОДРОБНОЕ ОПИСАНИЕ РАЗДЕЛОВ ВЕБ-ИНТЕРФЕЙСА
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 3. ПОДРОБНОЕ ОПИСАНИЕ РАЗДЕЛОВ ВЕБ-ИНТЕРФЕЙСА", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("3.1. Главный экран (Hero Section & Кинетический 3D-куб)", h2_style))
    story.append(Paragraph("Главный экран системы спроектирован по канонам минималистичного финансового интерфейса в тёмной минималистичной палитре (глубокий чёрный холст <code>#000000</code>, графитовые тонкие границы <code>#292d30</code>, шрифтовая пара из антиквы и гротеска).", body_style))
    story.append(Paragraph("• <b>Навигационный Header:</b> разделен на 3 зоны — левый монолитный бренд-знак VEYRA (с литерой V в рамке 28×28), центральную 7-кнопочную навигационную панель фиксированной высоты (36 px) и правую кнопку быстрого вызова скоринга («Оценить заёмщика»). Все элементы выровнены по строгому вертикальному центру.", bullet_style))
    story.append(Paragraph("• <b>Редакционный заголовок:</b> выполнен крупным шрифтом с засечками <code>font-editorial</code> (76 px на десктопе): <i>«Оценка кредитного риска»</i> без лишних отвлекающих подписей.", bullet_style))
    story.append(Paragraph("• <b>Метрики социального и технического доказательства:</b> компактная статусная строка под заголовком демонстрирует размер обучающей выборки (30 000), эталонный показатель ROC-AUC (0.7782), скорость SHAP-инференса (&lt; 5 мс) и число признаков (29).", bullet_style))
    story.append(Paragraph("• <b>Кинетический 3D Hero-куб:</b> интерактивная трехмерная WebGL-модель сегментированного куба (27 блоков с фасками и зазорами 0.043), медленно вращающаяся по 3 осям одновременно. Секции куба автономно совершают плавные механические повороты на 90 градусов и возвращаются в исходную сетку без пересечений и деформаций.", bullet_style))

    story.append(Paragraph("3.2. Раздел «Обзор и аналитика» (Dashboard портфеля)", h2_style))
    story.append(Paragraph("Панель мониторинга агрегирует статистику кредитного портфеля на основе всех накопленных в базе данных оценок (эндпоинт <code>GET /api/dashboard/stats</code>):", body_style))
    story.append(Paragraph("1. <b>Карточки ключевых показателей (KPI Cards):</b> общее количество оцененных заявок, средняя вероятность дефолта по портфелю, доля заёмщиков с низким, умеренным и высоким риском.", bullet_style))
    story.append(Paragraph("2. <b>Круговая диаграмма распределения риска (Donut Chart):</b> визуализирует пропорции портфеля с цветовым кодированием (Зеленый <code>#3ad389</code> — Низкий риск; Желтый <code>#ffca16</code> — Средний риск; Красный <code>#ff6465</code> — Высокий риск).", bullet_style))
    story.append(Paragraph("3. <b>Гистограмма плотности вероятностей (Probability Histogram):</b> группирует заёмщиков по диапазонам риска (0–10%, 10–20%, ..., 60%+), позволяя мгновенно обнаружить смещение портфеля в сторону дефолтной зоны.", bullet_style))
    story.append(Paragraph("4. <b>График динамики по дням (Area Line Chart):</b> демонстрирует изменение среднесуточного риска и общего потока заявок за последнюю неделю.", bullet_style))
    story.append(Paragraph("5. <b>Таблица последних скоринговых событий:</b> содержит 8 крайних решений с индикаторами риска, ссылкой на модальный отчет и кнопкой передачи в AI-ассистент.", bullet_style))

    story.append(Paragraph("3.3. Раздел «Оценка заёмщика» (Индивидуальный и пакетный скоринг)", h2_style))
    story.append(Paragraph("Раздел реализует два независимых сценария оценки кредитоспособности:", body_style))
    story.append(Paragraph("• <b>Вкладка 1: Индивидуальная экспресс-оценка:</b> интерактивная форма ввода параметров заёмщика, сгруппированная по 4 логическим блокам: общие данные (ФИО, лимит, возраст, пол, образование, брак), платёжная дисциплина за 6 месяцев (статусы просрочек PAY_0...PAY_6), выставленные счета (BILL_AMT1...BILL_AMT6) и фактически внесённые платежи (PAY_AMT1...PAY_AMT6). Предусмотрена кнопка моментального заполнения демонстрационными профилями («Надёжный клиент», «Клиент с просрочками», «Высокий риск дефолта»).", bullet_style))
    story.append(Paragraph("• <b>Вкладка 2: Массовая оценка по реестрам (Batch Scoring):</b> зона Drag-and-Drop для загрузки CSV-файлов. Позволяет за один клик оценить реестр из сотен или тысяч заёмщиков. Система отображает превью первых 15 результатов, сводку одобрений/отказов и генерирует обогащённый CSV-файл для скачивания (с добавленными колонками <code>DEFAULT_PROBABILITY</code>, <code>RISK_CATEGORY</code>, <code>RECOMMENDATION</code>).", bullet_style))

    story.append(Paragraph("3.4. Пример полного процесса оценки условного заёмщика", h2_style))
    story.append(Paragraph("Для демонстрации работы алгоритма рассмотрим оценку условного заёмщика <b>Иванова Алексея Сергеевича</b> (34 года, высшее образование, женат):", body_style))

    sample_table_data = [
        [Paragraph("<b>Параметр</b>", th_style), Paragraph("<b>Значение</b>", th_style), Paragraph("<b>Интерпретация</b>", th_style)],
        [Paragraph("Кредитный лимит (LIMIT_BAL)", td_bold), Paragraph("150 000 руб.", td_style), Paragraph("Умеренный запрашиваемый лимит", td_style)],
        [Paragraph("Последний счёт (BILL_AMT1)", td_bold), Paragraph("128 000 руб.", td_style), Paragraph("Высокая задолженность к лимиту", td_style)],
        [Paragraph("Последний платёж (PAY_AMT1)", td_bold), Paragraph("4 000 руб.", td_style), Paragraph("Внесён только минимальный платёж", td_style)],
        [Paragraph("Статус платежа (PAY_0)", td_bold), Paragraph("1 (задержка 1 мес.)", td_style), Paragraph("Начало формирования просрочки", td_style)],
        [Paragraph("Макс. задержка (MAX_DELAY)", td_bold), Paragraph("2 мес. (ранее)", td_style), Paragraph("Хронические задержки в истории", td_style)],
        [Paragraph("Утилизация (UTILIZATION_RATE)", td_bold), Paragraph("85.3%", td_style), Paragraph("Сконструированный признак (128k/150k)", td_style)],
    ]
    sample_table = Table(sample_table_data, colWidths=[160, 120, 243])
    sample_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(sample_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Результат инференса модели CatBoost:</b>", h3_style))
    story.append(Paragraph("• <b>Вероятность дефолта (PD):</b> <code>48.72%</code> $\\rightarrow$ <b>Категория риска: ВЫСОКИЙ РИСК</b> (порог $\\ge 45\\%$).", bullet_style))
    story.append(Paragraph("• <b>Топ-3 фактора повышения риска (SHAP +):</b> <code>PAY_0 = 1</code> (+0.38 к логарифму шансов), <code>MAX_DELAY = 2</code> (+0.31), <code>UTILIZATION_RATE = 0.85</code> (+0.14).", bullet_style))
    story.append(Paragraph("• <b>Фактор снижения риска (SHAP -):</b> <code>AGE = 34</code> (-0.05), <code>EDUCATION = 1</code> (-0.03).", bullet_style))
    story.append(Paragraph("• <b>Решение системы:</b> Отказ в автоматическом предоставлении стандартного лимита. Рекомендован ручной андеррайтинг либо одобрение со снижением лимита до 50 000 руб. и предоставлением обеспечения.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # ПРОДОЛЖЕНИЕ ЧАСТИ 3: РАЗДЕЛЫ МОДЕЛИ, АССИСТЕНТ, ИСТОРИЯ, RAG, НАСТРОЙКИ
    # =========================================================================
    story.append(Paragraph("3.5. Раздел «ML-модели» (Сравнительный аудит алгоритмов)", h2_style))
    story.append(Paragraph("Страница аналитики моделей (<code>/models/analytics</code>) служит инструментом аудита качества машинного обучения:", body_style))
    story.append(Paragraph("• <b>Сводная карточка сравнения:</b> таблица метрик (Accuracy, Precision, Recall, F1-Score, ROC-AUC, время обучения и латентность инференса) для CatBoost, Random Forest и Logistic Regression.", bullet_style))
    story.append(Paragraph("• <b>Интерактивные ROC-кривые:</b> пошаговые графики зависимости True Positive Rate от False Positive Rate для всех трех моделей. Наглядно иллюстрируют превосходство кривой CatBoost (площадь 0.7782) над случайным угадыванием (0.50) и линейной регрессией (0.7252).", bullet_style))
    story.append(Paragraph("• <b>Матрицы ошибок (Confusion Matrix Viewer):</b> переключатель моделей позволяет детально изучить распределение истинно положительных, ложноположительных, истинно отрицательных и ложноотрицательных исходов на 6 000 тестовых заёмщиках.", bullet_style))
    story.append(Paragraph("• <b>Глобальный график важности признаков (Global SHAP Importance):</b> горизонтальная столбчатая диаграмма 15 наиболее влиятельных финансовых атрибутов модели CatBoost.", bullet_style))

    story.append(Paragraph("3.6. Раздел «AI-ассистент» (Диалоговый консультант)", h2_style))
    story.append(Paragraph("AI-ассистент VEYRA представляет собой интеллектуальное диалоговое окно для андеррайтеров:", body_style))
    story.append(Paragraph("1. Пользователь может отправить любой вопрос по кредитному скорингу, статистике, регуляторным требованиям или конкретной заявке.", body_style))
    story.append(Paragraph("2. <b>Инъекция контекста заявки:</b> если в чат передана заявка (кнопка «Объяснить с AI» из истории или скоринга), вверху чата появляется бейдж контекста. Запрос автоматически обогащается точной PD, категорией риска и полным вектором SHAP-факторов заёмщика.", body_style))
    story.append(Paragraph("3. <b>Инъекция контекста базы знаний (RAG):</b> сервер производит семантический поиск по загруженным банковским документам и добавляет найденные выдержки в системный промпт.", body_style))
    story.append(Paragraph("4. <b>Выбор модели:</b> в выпадающем списке интерфейса доступны все модели, обнаруженные в локальном демоне Ollama (Qwen2.5, Ministral, Llama3). При недоступности Ollama активируется встроенный отказоустойчивый аналитический модуль VEYRA Expert Engine.", body_style))

    story.append(Paragraph("3.7. Раздел «История» (Журнал скоринговых событий)", h2_style))
    story.append(Paragraph("Раздел обеспечивает комплаенс и полный аудит кредитного конвейера:", body_style))
    story.append(Paragraph("• Хранит все выполненные оценки в таблице SQLite <code>evaluations</code> с пагинацией (по 50 записей).", bullet_style))
    story.append(Paragraph("• Полнотекстовый поиск по уникальному номеру заявки (<code>APP-20261112-...</code>) или имени заёмщика.", bullet_style))
    story.append(Paragraph("• Фильтрация по зонам риска (Все, Низкий, Средний, Высокий).", bullet_style))
    story.append(Paragraph("• Модальное окно детализации: просмотр всех исходных 23 атрибутов, рассчитанных SHAP-вкладов и заметок андеррайтера.", bullet_style))
    story.append(Paragraph("• Экспорт журнала в формат CSV (<code>GET /api/history/export/csv</code>) для выгрузки во внешние банковские хранилища.", bullet_style))

    story.append(Paragraph("3.8. База знаний (RAG) и Настройки", h2_style))
    story.append(Paragraph("• <b>База знаний:</b> реестр документов с отображением размера, даты загрузки и количества проиндексированных текстовых фрагментов (чанков). Поддерживает drag-and-drop загрузку файлов PDF, DOCX, TXT и встроенную форму тестирования релевантности поиска чанков.", body_style))
    story.append(Paragraph("• <b>Настройки:</b> интерфейс изменения порогов отсечения риска (порог низкого риска по умолчанию 0.20, порог высокого риска 0.45), выбора основной рабочей модели классификатора, настройки URL подключения к Ollama (<code>http://127.0.0.1:11434</code>) и лимита извлекаемых чанков <code>top_k</code>.", body_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 4. МОДЕЛИ МАШИННОГО ОБУЧЕНИЯ И АЛГОРИТМЫ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 4. МОДЕЛИ МАШИННОГО ОБУЧЕНИЯ И АЛГОРИТМЫ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("4.1. CatBoostClassifier (Основная модель классификации)", h2_style))
    story.append(Paragraph("<b>CatBoost 1.2.5</b> (разработка Яндекс) — алгоритм градиентного бустинга над решающими деревьями, признанный золотым стандартом для структурированных табличных данных.", body_style))
    story.append(Paragraph("<b>Математический принцип:</b> CatBoost строит аддитивный ансамбль из $M$ симметричных (oblivious) решающих деревьев:", body_style))
    story.append(Paragraph("$$\\hat{y}_i = \\sigma \\left( \\sum_{m=1}^M f_m(x_i) \\right) = \\frac{1}{1 + e^{-\\sum_{m=1}^M f_m(x_i)}}$$", ParagraphStyle('Formula', fontName='Arial', fontSize=9, alignment=1, spaceAfter=4)))
    story.append(Paragraph("Симметричные деревья используют одно и то же предикатное условие разбиения для всех узлов на заданной глубине, что радикально ускоряет инференс (до 0.0017 мс на объект), устраняет склонность к локальному переобучению и обеспечивает прямое вычисление индексов листьев через битовые маски.", body_style))
    story.append(Paragraph("<b>Функция потерь:</b> минимизируется бинарная кросс-энтропия (Logloss) со сбалансированными весами классов $w_0$ и $w_1$:", body_style))
    story.append(Paragraph("$$L(y, p) = - \\frac{1}{N} \\sum_{i=1}^N \\left[ w_1 y_i \\ln(p_i) + w_0 (1 - y_i) \\ln(1 - p_i) \\right]$$", ParagraphStyle('Formula2', fontName='Arial', fontSize=9, alignment=1, spaceAfter=4)))
    story.append(Paragraph("<b>Гиперпараметры в проекте:</b> <code>iterations=400</code>, <code>depth=6</code>, <code>learning_rate=0.06</code>, <code>auto_class_weights='Balanced'</code>, <code>random_seed=42</code>.", body_style))

    story.append(Paragraph("4.2. Random Forest Classifier (Бэггинг-ансамбль)", h2_style))
    story.append(Paragraph("<b>Scikit-learn 1.5.0:</b> ансамбль из 150 независимых решающих деревьев глубокой структуры (<code>max_depth=10</code>, <code>n_estimators=150</code>). Каждое дерево строится на случайной подвыборке наблюдений с возвращением (bootstrap) и случайном подмножестве признаков (feature bagging) по критерию расщепления Джини (Gini Impurity). Прогноз вероятности равен средней доле голосов деревьев за класс дефолта.", body_style))

    story.append(Paragraph("4.3. Logistic Regression (Линейный бенчмарк)", h2_style))
    story.append(Paragraph("<b>Scikit-learn 1.5.0:</b> классическая модель с L2-регуляризацией (Ridge), обученная на стандартизированных признаках (<code>StandardScaler</code>) с максимальным числом итераций 1000 и взвешиванием классов (<code>class_weight='balanced'</code>). Служит контрольным ориентиром для подтверждения необходимости использования нелинейных ансамблей.", body_style))

    story.append(Paragraph("4.4. SHAP TreeExplainer как инструмент XAI", h2_style))
    story.append(Paragraph("<b>SHAP 0.45.0:</b> специализированный модуль интерпретации, базирующийся на концепции вектора Шепли из кооперативной теории игр. Для древесных ансамблей CatBoost и Random Forest используется оптимизированный полиномиальный алгоритм <b>TreeSHAP</b> (Lundberg et al.), рассчитывающий точные локальные вклады каждого из 29 признаков за миллисекунды без монте-карло аппроксимаций.", body_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 5. ДАТАСЕТ И ИНЖИНИРИНГ ПРИЗНАКОВ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 5. ДАТАСЕТ И ИНЖИНИРИНГ ПРИЗНАКОВ (FEATURE ENGINEERING)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("5.1. Паспорт эталонного датасета", h2_style))
    story.append(Paragraph("В проекте использован открытый международный эталонный датасет <b>UCI Default of Credit Card Clients</b> (авторы: I-Cheng Yeh, Chung Hua University, Тайвань). Набор данных содержит реальные кредитные истории 30 000 держателей кредитных карт крупнейшего тайваньского банка-эмитента за период с апреля по октябрь 2005 года.", body_style))
    story.append(Paragraph("• <b>Целевая переменная:</b> <code>DEFAULT</code> (1 — клиент допустил дефолт по платежу в следующем месяце, 0 — обязательства исполнены вовремя). Доля дефолтов: <b>22.12%</b> (6 636 дефолтов на 23 364 добросовестных заёмщика).", bullet_style))
    story.append(Paragraph("• <b>Исходные признаки (23 атрибута):</b> размер лимита (<code>LIMIT_BAL</code>), демография (<code>SEX, EDUCATION, MARRIAGE, AGE</code>), статусы платежей за 6 месяцев (<code>PAY_0, PAY_2...PAY_6</code>: -1 вовремя, 0 минимальный платёж, 1..8 задержка в месяцах), суммы выставленных счетов (<code>BILL_AMT1...BILL_AMT6</code>), фактически внесённые суммы (<code>PAY_AMT1...PAY_AMT6</code>).", bullet_style))

    story.append(Paragraph("5.2. Сконструированные признаки (+6 индикаторов)", h2_style))
    story.append(Paragraph("Для обогащения обучающей выборки предметными банковскими знаниями в функции <code>engineer_features()</code> модуля <code>train_models.py</code> реализована генерация 6 финансовых коэффициентов:", body_style))

    fe_table_data = [
        [Paragraph("<b>Признак</b>", th_style), Paragraph("<b>Формула расчета</b>", th_style), Paragraph("<b>Экономический смысл в риск-менеджменте</b>", th_style)],
        [
            Paragraph("UTILIZATION_RATE", td_bold),
            Paragraph("clip(BILL_AMT1 / (LIMIT_BAL + 1), -1, 3)", td_style),
            Paragraph("Коэффициент утилизации лимита. Значения > 80% свидетельствуют о высокой долговой нагрузке и кассовом разрыве.", td_style)
        ],
        [
            Paragraph("AVG_BILL_AMT", td_bold),
            Paragraph("mean(BILL_AMT1 ... BILL_AMT6)", td_style),
            Paragraph("Среднемесячный объём задолженности за наблюдаемое полугодие. Сглаживает разовые всплески трат.", td_style)
        ],
        [
            Paragraph("AVG_PAY_AMT", td_bold),
            Paragraph("mean(PAY_AMT1 ... PAY_AMT6)", td_style),
            Paragraph("Среднемесячный объём фактических выплат заемщика. Характеризует реальную платежеспособность.", td_style)
        ],
        [
            Paragraph("PAY_TO_BILL_RATIO", td_bold),
            Paragraph("clip(PAY_AMT1 / (BILL_AMT1 + 1), 0, 2)", td_style),
            Paragraph("Коэффициент покрытия долга текущим платежом. Значения < 0.1 указывают на внесение лишь обязательного минимума.", td_style)
        ],
        [
            Paragraph("MAX_DELAY", td_bold),
            Paragraph("max(PAY_0, PAY_2 ... PAY_6)", td_style),
            Paragraph("Максимальная глубина просрочки за 6 месяцев. Критический стресс-индикатор кредитной истории.", td_style)
        ],
        [
            Paragraph("BILL_GROWTH", td_bold),
            Paragraph("clip((BILL_AMT1 - BILL_AMT6)/(LIMIT_BAL + 1), -2, 2)", td_style),
            Paragraph("Динамика прироста задолженности относительно лимита за полгода. Быстрый рост сигнализирует о потере контроля над расходами.", td_style)
        ],
    ]
    fe_table = Table(fe_table_data, colWidths=[110, 160, 253])
    fe_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(fe_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.3. Предобработка и предотвращение утечки данных", h2_style))
    story.append(Paragraph("• <b>Очистка категориальных кодов:</b> в соответствии с документацией UCI категории <code>EDUCATION</code> 0, 5, 6 объединены с кодом 4 («Другое»); категория <code>MARRIAGE</code> 0 объединена с кодом 3 («Другое»).", body_style))
    story.append(Paragraph("• <b>Строгое исключение Data Leakage:</b> масштабирование <code>StandardScaler</code> обучается (<code>fit_transform</code>) <b>исключительно на 24 000 обучающих примерах</b>. Тестовые 6 000 примеров и входящие одиночные заявки трансформируются через <code>scaler.transform()</code> без обновления среднего и дисперсии.", body_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 6. ПРОЦЕСС ОБУЧЕНИЯ МОДЕЛЕЙ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 6. ПРОЦЕСС ОБУЧЕНИЯ МОДЕЛЕЙ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("Процесс обучения реализован в виде независимого воспроизводимого скрипта <code>VEYRA/backend/ml/training/train_models.py</code>. Разделение этапа обучения и этапа инференса гарантирует высокую стабильность и низкое потребление ресурсов сервера в продакшене.", body_style))
    story.append(Paragraph("<b>Жизненный цикл модели:</b>", body_style))
    story.append(Paragraph("1. Загрузка исходного датасета из <code>data/processed/credit_clients_clean.csv</code>.", bullet_style))
    story.append(Paragraph("2. Применение инжиниринга признаков и стратифицированное разбиение выборки (<code>test_size=0.2, random_state=42, stratify=y</code>).", bullet_style))
    story.append(Paragraph("3. Обучение трех классификаторов с автоматическим замером времени обучения и скорости инференса.", bullet_style))
    story.append(Paragraph("4. Расчет полного набора метрик качества, матрицы ошибок и координат ROC-кривых на отложенной тестовой выборке.", bullet_style))
    story.append(Paragraph("5. Инициализация объекта <code>shap.TreeExplainer(catboost_model)</code> и расчёт глобальной матрицы важности признаков.", bullet_style))
    story.append(Paragraph("6. Сериализация обученных моделей в директорию <code>artifacts/models/</code> (<code>catboost_model.cbm</code>, <code>rf_model.joblib</code>, <code>logreg_model.joblib</code>, <code>preprocessor.joblib</code>, <code>shap_explainer.joblib</code>).", bullet_style))
    story.append(Paragraph("7. Экспорт предрассчитанных метрик в JSON-файлы директории <code>artifacts/metrics/</code>.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 7. МЕТРИКИ КАЧЕСТВА И СРАВНИТЕЛЬНЫЙ АНАЛИЗ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 7. МЕТРИКИ КАЧЕСТВА И СРАВНИТЕЛЬНЫЙ АНАЛИЗ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("7.1. Сводная таблица результатов на тестовой выборке (6 000 заёмщиков)", h2_style))
    story.append(Paragraph("Ниже представлены <b>фактические результаты экспериментов</b>, зафиксированные в файле <code>artifacts/metrics/metrics_comparison.json</code>:", body_style))

    metrics_table_data = [
        [
            Paragraph("<b>Модель классификации</b>", th_style),
            Paragraph("<b>ROC-AUC</b>", th_style),
            Paragraph("<b>Recall (Полнота)</b>", th_style),
            Paragraph("<b>Precision</b>", th_style),
            Paragraph("<b>F1-Score</b>", th_style),
            Paragraph("<b>Accuracy</b>", th_style),
            Paragraph("<b>Время обучения</b>", th_style),
            Paragraph("<b>Инференс 1 заявки</b>", th_style),
        ],
        [
            Paragraph("<b>CatBoostClassifier (Основная)</b>", td_bold),
            Paragraph("<b>0.7782</b>", td_bold),
            Paragraph("<b>62.09%</b>", td_bold),
            Paragraph("46.45%", td_style),
            Paragraph("<b>0.5314</b>", td_bold),
            Paragraph("75.78%", td_style),
            Paragraph("3.75 сек", td_style),
            Paragraph("<b>0.0017 мс</b>", td_bold),
        ],
        [
            Paragraph("Random Forest (150 деревьев)", td_style),
            Paragraph("0.7769", td_style),
            Paragraph("57.05%", td_style),
            Paragraph("<b>51.11%</b>", td_style),
            Paragraph("0.5392", td_style),
            Paragraph("<b>78.43%</b>", td_style),
            Paragraph("1.30 сек", td_style),
            Paragraph("0.0243 мс", td_style),
        ],
        [
            Paragraph("Logistic Regression (L2, Ridge)", td_style),
            Paragraph("0.7252", td_style),
            Paragraph("63.30%", td_style),
            Paragraph("41.96%", td_style),
            Paragraph("0.5047", td_style),
            Paragraph("72.52%", td_style),
            Paragraph("0.07 сек", td_style),
            Paragraph("0.0007 мс", td_style),
        ],
    ]
    metrics_table = Table(metrics_table_data, colWidths=[120, 52, 60, 52, 52, 52, 65, 70])
    metrics_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#f1f5f9')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(metrics_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("7.2. Анализ матриц ошибок (Confusion Matrices) и асимметрии потерь", h2_style))
    story.append(Paragraph("В таблице представлены фактические значения матриц сопряжённости на 6 000 клиентах (исходный файл <code>confusion_matrices.json</code>):", body_style))

    cm_table_data = [
        [Paragraph("<b>Модель</b>", th_style), Paragraph("<b>True Neg (TN)</b>", th_style), Paragraph("<b>False Pos (FP)</b>", th_style), Paragraph("<b>False Neg (FN)</b>", th_style), Paragraph("<b>True Pos (TP)</b>", th_style), Paragraph("<b>Интерпретация в кредитовании</b>", th_style)],
        [
            Paragraph("<b>CatBoostClassifier</b>", td_bold),
            Paragraph("3 723", td_style),
            Paragraph("950", td_style),
            Paragraph("<b>503</b>", td_bold),
            Paragraph("<b>824</b>", td_bold),
            Paragraph("Оптимальный баланс: выявил 824 дефолта из 1 327 при умеренном объёме ложных тревог.", td_style)
        ],
        [
            Paragraph("Random Forest", td_style),
            Paragraph("3 949", td_style),
            Paragraph("724", td_style),
            Paragraph("570", td_style),
            Paragraph("757", td_style),
            Paragraph("Консервативная модель: выше Precision, но пропустил на 67 дефолтов больше, чем CatBoost.", td_style)
        ],
        [
            Paragraph("Logistic Regression", td_style),
            Paragraph("3 511", td_style),
            Paragraph("1 162", td_style),
            Paragraph("487", td_style),
            Paragraph("840", td_style),
            Paragraph("Линейная модель: выявила 840 дефолтов, но дала 1 162 ложных отказа хорошим клиентам.", td_style)
        ],
    ]
    cm_table = Table(cm_table_data, colWidths=[105, 55, 55, 55, 55, 198])
    cm_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(cm_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Обоснование выбора CatBoostClassifier как основной модели системы:</b>", h3_style))
    story.append(Paragraph("1. <b>Наивысший ROC-AUC (0.7782):</b> гарантирует наилучшее ранжирование клиентов по всей шкале риска, что критично для правильного выставления процентных ставок в зависимости от зоны риска.", bullet_style))
    story.append(Paragraph("2. <b>Экономика ошибок (FN vs FP):</b> в банковской практике финансовый ущерб от выдачи кредита банкроту (ошибка FN) в 5–10 раз превышает упущенную прибыль от ложного отказа надежному заёмщику (ошибка FP). CatBoost сокращает число опасных пропусков дефолта до 503, обеспечивая высокую полноту выявления (Recall 62.09%).", bullet_style))
    story.append(Paragraph("3. <b>Абсолютная скорость инференса:</b> время расчёта вероятности составляет <b>0.0017 миллисекунды</b> на клиента, что позволяет обрабатывать пакеты из десятков тысяч заявок практически мгновенно.", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 8. МЕТОДОЛОГИЯ ОЦЕНКИ КРЕДИТНОГО РИСКА
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 8. МЕТОДОЛОГИЯ ОЦЕНКИ КРЕДИТНОГО РИСКА И ЗОНЫ ПРИНЯТИЯ РЕШЕНИЙ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("8.1. Базельские принципы и сегментация зон риска", h2_style))
    story.append(Paragraph("В соответствии со стандартом <b>Basel II / Basel III</b> оценка ожидаемых кредитных потерь банка (Expected Loss, EL) рассчитывается по классической формуле: $$EL = PD \\times LGD \\times EAD$$, где <i>PD (Probability of Default)</i> — вероятность дефолта заёмщика; <i>LGD (Loss Given Default)</i> — доля потерь при наступлении дефолта; <i>EAD (Exposure at Default)</i> — объем требований под риском на момент дефолта. Система VEYRA непосредственно вычисляет показатель $PD$.", body_style))
    story.append(Paragraph("На основе калибровки вероятностей в системе установлены 3 регуляторные зоны риска (настраиваемые в таблице <code>settings</code>):", body_style))
    story.append(Paragraph("• <b>Зеленая зона — Низкий риск ($PD < 20\\%$):</b> автоматическое одобрение кредитной заявки на стандартных условиях. Заёмщик демонстрирует безупречную дисциплину и умеренную долговую нагрузку.", bullet_style))
    story.append(Paragraph("• <b>Желтая зона — Средний риск ($20\\% \\le PD < 45\\%$):</b> одобрение кредита с применением компенсирующих мер (снижение запрашиваемого лимита на 30–50%, повышение процентной ставки, привлечение созаёмщика или залога).", bullet_style))
    story.append(Paragraph("• <b>Красная зона — Высокий риск ($PD \\ge 45\\%$):</b> автоматический отказ либо передача заявки на углублённый ручной андеррайтинг. С высокой вероятностью у заёмщика возникнет дефолт в течение 30 дней.", bullet_style))

    story.append(make_callout("Вероятность дефолта PD, рассчитываемая моделью, является статистической оценкой математического ожидания неплатежа для группы клиентов с аналогичным признаковым описанием. Она не является абсолютной детерминированной гарантией банкротства конкретного лица, но обеспечивает статистически доказанное снижение кредитных убытков кредитного портфеля."))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 9. ОБЪЯСНИМЫЙ ИИ (XAI) И ТЕХНОЛОГИЯ SHAP
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 9. ОБЪЯСНИМЫЙ ИИ (XAI) И ТЕХНОЛОГИЯ SHAP", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("9.1. Математический аппарат значений Шепли", h2_style))
    story.append(Paragraph("Основной барьер для внедрения сложных алгоритмов машинного обучения в банковском секторе — проблема «черного ящика» (Black Box). Регуляторы требуют прозрачного обоснования причин отказа в кредитовании. В системе VEYRA данная проблема решена интеграцией аддитивных объяснений Шепли (<b>SHAP</b>, Scott Lundberg).", body_style))
    story.append(Paragraph("Значение Шепли $\\phi_i$ представляет собой средний маргинальный вклад признака $i$ в исходное предсказание модели по всем возможным коалициям признаков $S \\subseteq F \\setminus \\{i\\}$:", body_style))
    story.append(Paragraph("$$\\phi_i(x) = \\sum_{S \\subseteq F \\setminus \\{i\\}} \\frac{|S|! (|F| - |S| - 1)!}{|F|!} \\left[ f(S \\cup \\{i\\}) - f(S) \\right]$$", ParagraphStyle('FormulaSHAP', fontName='Arial', fontSize=8.5, alignment=1, spaceAfter=4)))
    story.append(Paragraph("Итоговый прогноз модели для конкретного заёмщика равен сумме базового ожидания модели $\\phi_0$ и персональных вкладов всех признаков: $f(x) = \\phi_0 + \\sum_{i=1}^M \\phi_i(x)$.", body_style))

    story.append(Paragraph("9.2. Глобальная значимость признаков (Global SHAP)", h2_style))
    story.append(Paragraph("Анализ матрицы <code>global_shap.json</code> выявил 15 наиболее значимых факторов в модели CatBoost по всей популяции заёмщиков:", body_style))

    shap_table_data = [
        [Paragraph("<b>Ранг</b>", th_style), Paragraph("<b>Признак</b>", th_style), Paragraph("<b>Русское наименование</b>", th_style), Paragraph("<b>Mean |SHAP|</b>", th_style), Paragraph("<b>Влияние на риск</b>", th_style)],
        [Paragraph("1", td_bold), Paragraph("PAY_0", td_style), Paragraph("Статус платежа в последний месяц", td_style), Paragraph("0.4015", td_bold), Paragraph("Доминирующий фактор риска дефолта", td_style)],
        [Paragraph("2", td_bold), Paragraph("MAX_DELAY", td_bold), Paragraph("Макс. задержка платежа за 6 мес.", td_style), Paragraph("0.3715", td_bold), Paragraph("Сконструированный стресс-индикатор", td_style)],
        [Paragraph("3", td_bold), Paragraph("UTILIZATION_RATE", td_bold), Paragraph("Коэффициент использования лимита", td_style), Paragraph("0.1523", td_bold), Paragraph("Показывает закредитованность заемщика", td_style)],
        [Paragraph("4", td_bold), Paragraph("LIMIT_BAL", td_style), Paragraph("Размер кредитного лимита", td_style), Paragraph("0.1429", td_style), Paragraph("Высокий лимит чаще снижает риск дефолта", td_style)],
        [Paragraph("5", td_bold), Paragraph("BILL_GROWTH", td_bold), Paragraph("Относительный прирост долга", td_style), Paragraph("0.0913", td_style), Paragraph("Быстрый набор долга повышает риск", td_style)],
        [Paragraph("6", td_bold), Paragraph("PAY_AMT2", td_style), Paragraph("Сумма платежа 2 месяца назад", td_style), Paragraph("0.0909", td_style), Paragraph("Крупные выплаты снижают риск", td_style)],
        [Paragraph("7", td_bold), Paragraph("PAY_AMT3", td_style), Paragraph("Сумма платежа 3 месяца назад", td_style), Paragraph("0.0805", td_style), Paragraph("Регулярность снижает скоринговый балл", td_style)],
        [Paragraph("8", td_bold), Paragraph("BILL_AMT1", td_style), Paragraph("Текущая сумма задолженности", td_style), Paragraph("0.0740", td_style), Paragraph("Влияет в связке с лимитом", td_style)],
        [Paragraph("9", td_bold), Paragraph("PAY_AMT1", td_style), Paragraph("Сумма последнего платежа", td_style), Paragraph("0.0650", td_style), Paragraph("Гашение долга снижает вероятность дефолта", td_style)],
        [Paragraph("10", td_bold), Paragraph("AVG_PAY_AMT", td_bold), Paragraph("Среднемесячный платёж за полгода", td_style), Paragraph("0.0632", td_style), Paragraph("Общая платёжеспособность клиента", td_style)],
    ]
    shap_table = Table(shap_table_data, colWidths=[35, 110, 165, 75, 138])
    shap_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(shap_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("9.3. Локальная декомпозиция отдельного решения", h2_style))
    story.append(Paragraph("При каждом расчете заёмщика в модуле <code>scorer.py</code> вызывается метод <code>explainer.shap_values(row_df)</code>. Система формирует упорядоченный список факторов:", body_style))
    story.append(Paragraph("• <b>Факторы, повышающие риск ($\\phi_i > 0$):</b> окрашиваются в интерфейсе красным цветом. Например, задержка платежа на 2 месяца добавляет $+0.42$ к логарифму шансов дефолта.", bullet_style))
    story.append(Paragraph("• <b>Факторы, снижающие риск ($\\phi_i < 0$):</b> окрашиваются в зеленый цвет. Например, крупный кредитный лимит и своевременный платёж отнимают $-0.28$ от риска.", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 10. AI-АССИСТЕНТ И OLLAMA
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 10. AI-АССИСТЕНТ И OLLAMA", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("10.1. Разделение обязанностей между ML и LLM", h2_style))
    story.append(Paragraph("В архитектуре VEYRA реализовано строгое разграничение ролей:", body_style))
    story.append(Paragraph("• <b>Классификатор CatBoost</b> — строго детерминированная численная ML-модель. Она рассчитывает точную вероятность дефолта $PD$, категорию риска и вектор SHAP. LLM категорически запрещено самостоятельно выдумывать или корректировать вероятность дефолта.", bullet_style))
    story.append(Paragraph("• <b>Языковая модель LLM</b> — выполняет функции финансового аналитика-консультанта. Она вербализует результаты CatBoost понятным человеческим языком, готовит структурированные кредитные заключения для кредитного комитета и сопоставляет профиль клиента с нормативами Базеля.", bullet_style))

    story.append(Paragraph("10.2. Интеграция с локальной Ollama и Expert Engine Fallback", h2_style))
    story.append(Paragraph("Подключение к LLM осуществляется через REST API Ollama (<code>http://127.0.0.1:11434/api/generate</code>) с асинхронным HTTP-клиентом <code>httpx</code>:", body_style))
    story.append(Paragraph("• <b>Поддерживаемые модели:</b> <code>qwen2.5:1.5b</code> (дефолтная компактная модель), <code>ministral-3:3b</code>, <code>llama3.2</code>.", bullet_style))
    story.append(Paragraph("• <b>VEYRA Expert Engine:</b> если демон Ollama не запущен или локальная LLM недоступна, система автоматически переключается на встроенный детерминированный движок финансовой аналитики, генерирующий развёрнутые экспертные ответы по правилам риск-менеджмента.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 11. БАЗА ЗНАНИЙ И ТЕХНОЛОГИЯ RAG
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 11. БАЗА ЗНАНИЙ И ТЕХНОЛОГИЯ RAG", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("11.1. Архитектура и пайплайн Retrieval-Augmented Generation", h2_style))
    story.append(Paragraph("Подсистема RAG (модуль <code>VEYRA/backend/rag/rag_engine.py</code>) обеспечивает обоснованность ответов ассистента регуляторными первоисточниками, исключая эффект галлюцинаций LLM:", body_style))
    story.append(Paragraph("1. <b>Извлечение текста:</b> модуль поддерживает чтение документов в форматах <code>.pdf</code> (через библиотеку <code>pypdf.PdfReader</code>), <code>.docx</code> (через <code>docx.Document</code>) и <code>.txt / .md</code>.", bullet_style))
    story.append(Paragraph("2. <b>Чанкинг текста (Chunking):</b> непрерывный текст делится на фрагменты фиксированного размера по 500 символов с взаимным перекрытием (overlap) 80 символов с привязкой к границам предложений.", bullet_style))
    story.append(Paragraph("3. <b>Векторный индекс:</b> используется модель <code>TfidfVectorizer(max_features=5000, ngram_range=(1, 2))</code> из библиотеки scikit-learn. Векторизатор строит разреженную матрицу частот n-грамм по корпусу чанков.", bullet_style))
    story.append(Paragraph("4. <b>Семантический поиск:</b> входящий запрос пользователя векторизуется, после чего вычисляется косинусное сходство (<code>cosine_similarity</code>) со всеми чанками базы. Извлекаются <code>top_k</code> (по умолчанию 3) наиболее релевантных фрагментов.", bullet_style))
    story.append(Paragraph("5. <b>Аугментация контекста:</b> найденные текстовые цитаты автоматически инжектируются в секцию <code>КОНТЕКСТ ИЗ БАЗЫ ЗНАНИЙ (RAG)</code> системного промпта LLM перед вызовом генерации ответа.", bullet_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 12. АРХИТЕКТУРА БАЗЫ ДАННЫХ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 12. АРХИТЕКТУРА БАЗЫ ДАННЫХ SQLITE (WAL)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("12.1. Спецификация реляционных таблиц", h2_style))
    story.append(Paragraph("Хранение данных реализовано в легковесной СУБД <b>SQLite 3</b> (файл <code>data/veyra.db</code>) с обязательной активацией режима <code>PRAGMA journal_mode=WAL;</code> (Write-Ahead Logging), что обеспечивает высокую скорость параллельного чтения и записи без блокировок. Схема включает 4 основные таблицы:", body_style))

    db_table_data = [
        [Paragraph("<b>Таблица</b>", th_style), Paragraph("<b>Поле</b>", th_style), Paragraph("<b>Тип данных</b>", th_style), Paragraph("<b>Связи / Назначение</b>", th_style)],
        [Paragraph("evaluations", td_bold), Paragraph("id", td_bold), Paragraph("INTEGER PK", td_style), Paragraph("Автоинкрементный первичный ключ", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("application_id", td_style), Paragraph("TEXT UNIQUE", td_style), Paragraph("Уникальный банковский номер заявки (APP-...)", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("created_at", td_style), Paragraph("TEXT", td_style), Paragraph("ISO 8601 временная метка создания заявки", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("borrower_name", td_style), Paragraph("TEXT", td_style), Paragraph("ФИО заёмщика / наименование реестра", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("limit_bal, age, sex...", td_style), Paragraph("REAL / INTEGER", td_style), Paragraph("Базовые демографические и кредитные атрибуты", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("default_probability", td_style), Paragraph("REAL", td_style), Paragraph("Рассчитанная вероятность дефолта (0.0000..1.0000)", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("risk_category", td_style), Paragraph("TEXT", td_style), Paragraph("Категория риска: Низкий / Средний / Высокий", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("model_used", td_style), Paragraph("TEXT", td_style), Paragraph("Использованная модель (CatBoostClassifier)", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("input_data_json", td_style), Paragraph("TEXT (JSON)", td_style), Paragraph("Полный снимок всех 23 сырых входных параметров", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("shap_factors_json", td_style), Paragraph("TEXT (JSON)", td_style), Paragraph("Массив локальных факторов SHAP с вкладами", td_style)],
        [Paragraph("evaluations", td_bold), Paragraph("decision_notes", td_style), Paragraph("TEXT", td_style), Paragraph("Текстовая рекомендация и заметки андеррайтера", td_style)],
        [Paragraph("documents", td_bold), Paragraph("id, filename, file_type", td_style), Paragraph("INT PK, TEXT, TEXT", td_style), Paragraph("Метаданные загруженного в RAG документа", td_style)],
        [Paragraph("documents", td_bold), Paragraph("file_size, total_chunks", td_style), Paragraph("INTEGER, INTEGER", td_style), Paragraph("Размер файла в байтах и количество чанков", td_style)],
        [Paragraph("document_chunks", td_bold), Paragraph("id, document_id", td_style), Paragraph("INT PK, INT FK", td_style), Paragraph("Внешний ключ -> documents(id) ON DELETE CASCADE", td_style)],
        [Paragraph("document_chunks", td_bold), Paragraph("chunk_index, content", td_style), Paragraph("INTEGER, TEXT", td_style), Paragraph("Порядковый номер и текст фрагмента (500 символов)", td_style)],
        [Paragraph("settings", td_bold), Paragraph("key, value", td_style), Paragraph("TEXT PK, TEXT", td_style), Paragraph("Хранилище ключ-значение системных настроек", td_style)],
    ]
    db_table = Table(db_table_data, colWidths=[85, 110, 85, 243])
    db_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(db_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("12.2. ER-диаграмма реляционной модели данных", h2_style))
    er_ascii = """
+-----------------------+                    +-----------------------------+
|       documents       | 1                N |       document_chunks       |
|-----------------------|-------------------<|-----------------------------|
| PK id (INTEGER)       |                    | PK id (INTEGER)             |
|    filename (TEXT)    |                    | FK document_id (INTEGER)    |
|    file_type (TEXT)   |                    |    chunk_index (INTEGER)    |
|    file_size (INTEGER)|                    |    content (TEXT)           |
|    total_chunks (INT) |                    |    embedding_json (TEXT)    |
|    status (TEXT)      |                    +-----------------------------+
+-----------------------+
                                             +-----------------------------+
+-----------------------+                    |          settings           |
|      evaluations      |                    |-----------------------------|
|-----------------------|                    | PK key (TEXT)               |
| PK id (INTEGER)       |                    |    value (TEXT)             |
|    application_id(TXT)|                    +-----------------------------+
|    created_at (TEXT)  |
|    borrower_name (TXT)|
|    default_prob (REAL)|
|    risk_category (TXT)|
|    input_data (JSON)  |
|    shap_factors (JSON)|
+-----------------------+
    """
    story.append(Paragraph(f"<pre>{er_ascii}</pre>", code_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 13. СПЕЦИФИКАЦИЯ ПРОГРАММНОГО ИНТЕРФЕЙСА (REST API)
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 13. СПЕЦИФИКАЦИЯ ПРОГРАММНОГО ИНТЕРФЕЙСА (REST API)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("Серверный API построен на базе фреймворка FastAPI с префиксом <code>/api</code>. Реализована строгая валидация типов через Pydantic. Ниже приведена полная спецификация маршрутов:", body_style))

    api_table_data = [
        [Paragraph("<b>Метод</b>", th_style), Paragraph("<b>Endpoint</b>", th_style), Paragraph("<b>Назначение</b>", th_style), Paragraph("<b>Формат Payload / Response</b>", th_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/system/status", td_style), Paragraph("Проверка доступности API, моделей и Ollama", td_style), Paragraph("JSON: status, models_loaded, ollama", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/dashboard/stats", td_style), Paragraph("Сводная аналитика портфеля и динамика", td_style), Paragraph("JSON: total_count, risk_dist, histogram", td_style)],
        [Paragraph("POST", td_bold), Paragraph("/api/scoring/predict", td_style), Paragraph("Индивидуальный скоринг одного заёмщика", td_style), Paragraph("Req: 23 фичи -> Res: prob, risk, SHAP", td_style)],
        [Paragraph("POST", td_bold), Paragraph("/api/scoring/batch", td_style), Paragraph("Пакетный скоринг реестра заёмщиков", td_style), Paragraph("Multipart: CSV файл -> Res: summary, batch_id", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/scoring/download-batch/{id}", td_style), Paragraph("Скачивание обогащённого CSV-реестра", td_style), Paragraph("Stream: text/csv вложение", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/scoring/template", td_style), Paragraph("Скачивание эталонного CSV-шаблона", td_style), Paragraph("Stream: 5 строк с валидными колонками", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/models/analytics", td_style), Paragraph("Метрики ROC, CM, глобальный SHAP", td_style), Paragraph("JSON: models, roc_curves, confusion_mat", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/history", td_style), Paragraph("Журнал заявок с пагинацией и поиском", td_style), Paragraph("Query: search, risk, limit, offset -> JSON", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/history/{eval_id}", td_style), Paragraph("Полная детализация заявки по ID", td_style), Paragraph("JSON: input_data, shap_factors", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/history/export/csv", td_style), Paragraph("Экспорт всего журнала скоринга в CSV", td_style), Paragraph("Stream: text/csv вложение", td_style)],
        [Paragraph("GET", td_bold), Paragraph("/api/rag/documents", td_style), Paragraph("Список документов базы знаний", td_style), Paragraph("JSON: массив файлов с размером и чанками", td_style)],
        [Paragraph("POST", td_bold), Paragraph("/api/rag/upload", td_style), Paragraph("Загрузка и индексация PDF/DOCX/TXT", td_style), Paragraph("Multipart: файл -> Res: doc_info", td_style)],
        [Paragraph("DELETE", td_bold), Paragraph("/api/rag/documents/{id}", td_style), Paragraph("Удаление документа и его чанков", td_style), Paragraph("JSON: status: success, deleted_id", td_style)],
        [Paragraph("POST", td_bold), Paragraph("/api/rag/query", td_style), Paragraph("Тестовый поиск релевантных чанков", td_style), Paragraph("JSON: query, top_k -> Res: results", td_style)],
        [Paragraph("POST", td_bold), Paragraph("/api/ai/chat", td_style), Paragraph("Диалог с AI-ассистентом с ML-контекстом", td_style), Paragraph("JSON: messages, ml_context -> Res: message", td_style)],
        [Paragraph("GET/POST", td_bold), Paragraph("/api/settings", td_style), Paragraph("Чтение и обновление системных настроек", td_style), Paragraph("JSON: пороги риска, URL Ollama, модель", td_style)],
    ]
    api_table = Table(api_table_data, colWidths=[55, 145, 155, 168])
    api_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(api_table)

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 14. СВОДНЫЙ ТЕХНОЛОГИЧЕСКИЙ СТЕК
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 14. СВОДНЫЙ ТЕХНОЛОГИЧЕСКИЙ СТЕК", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    stack_table_data = [
        [Paragraph("<b>Категория</b>", th_style), Paragraph("<b>Технология / Пакет</b>", th_style), Paragraph("<b>Версия</b>", th_style), Paragraph("<b>Роль в системе VEYRA</b>", th_style)],
        [Paragraph("Backend Core", td_bold), Paragraph("Python", td_style), Paragraph("3.13.x", td_style), Paragraph("Основной язык программирования серверной части", td_style)],
        [Paragraph("Backend Core", td_bold), Paragraph("FastAPI", td_style), Paragraph("0.115.x", td_style), Paragraph("Асинхронный веб-фреймворк REST API", td_style)],
        [Paragraph("Backend Core", td_bold), Paragraph("Uvicorn", td_style), Paragraph("0.30.x", td_style), Paragraph("Высокопроизводительный ASGI веб-сервер", td_style)],
        [Paragraph("Machine Learning", td_bold), Paragraph("CatBoost", td_style), Paragraph("1.2.5+", td_style), Paragraph("Основной классификатор дефолта (градиентный бустинг)", td_style)],
        [Paragraph("Machine Learning", td_bold), Paragraph("Scikit-Learn", td_style), Paragraph("1.5.0+", td_style), Paragraph("Random Forest, Logistic Regression, StandardScaler, метрики", td_style)],
        [Paragraph("Explainable AI", td_bold), Paragraph("SHAP", td_style), Paragraph("0.45.0+", td_style), Paragraph("TreeExplainer для расчета вкладов признаков Шепли", td_style)],
        [Paragraph("Data Processing", td_bold), Paragraph("Pandas & NumPy", td_style), Paragraph("2.2.0+ / 1.26+", td_style), Paragraph("Манипуляции с матрицами, Feature Engineering", td_style)],
        [Paragraph("Database", td_bold), Paragraph("SQLite 3 (WAL)", td_style), Paragraph("3.45+", td_style), Paragraph("Реляционное хранилище заявок, документов и настроек", td_style)],
        [Paragraph("RAG Engine", td_bold), Paragraph("pypdf & python-docx", td_style), Paragraph("4.2.0+ / 1.1.0+", td_style), Paragraph("Парсинг документов базы знаний PDF и DOCX", td_style)],
        [Paragraph("LLM Engine", td_bold), Paragraph("Ollama API (Qwen 2.5)", td_style), Paragraph("0.4.0+ (1.5b)", td_style), Paragraph("Интеллектуальный ассистент кредитного аналитика", td_style)],
        [Paragraph("Frontend UI", td_bold), Paragraph("React", td_style), Paragraph("18.3.1", td_style), Paragraph("Компонентный пользовательский интерфейс", td_style)],
        [Paragraph("Frontend Build", td_bold), Paragraph("Vite", td_style), Paragraph("6.1.0", td_style), Paragraph("Молниеносный сборщик модулей и HMR", td_style)],
        [Paragraph("Frontend Types", td_bold), Paragraph("TypeScript", td_style), Paragraph("5.7.3", td_style), Paragraph("Статическая типизация клиентского кода", td_style)],
        [Paragraph("3D Graphics", td_bold), Paragraph("Three.js", td_style), Paragraph("0.187.0", td_style), Paragraph("Кинетический 3D-куб Hero-экрана WebGL", td_style)],
        [Paragraph("Charts & Visuals", td_bold), Paragraph("Recharts", td_style), Paragraph("2.15.1", td_style), Paragraph("Интерактивные диаграммы ROC, гистограммы, графики", td_style)],
        [Paragraph("Styling & Icons", td_bold), Paragraph("Tailwind CSS / Lucide", td_style), Paragraph("3.4.17 / 0.475", td_style), Paragraph("Стилистика Dark Financial Dashboard и векторные иконки", td_style)],
        [Paragraph("PDF Reporting", td_bold), Paragraph("ReportLab", td_style), Paragraph("5.0.0", td_style), Paragraph("Генерация официальной академической документации", td_style)],
    ]
    stack_table = Table(stack_table_data, colWidths=[90, 125, 65, 243])
    stack_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(stack_table)

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 15. РУКОВОДСТВО ПО УСТАНОВКЕ И ЗАПУСКУ СИСТЕМЫ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 15. РУКОВОДСТВО ПО УСТАНОВКЕ И ЗАПУСКУ СИСТЕМЫ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("15.1. Системные требования", h2_style))
    story.append(Paragraph("• <b>ОС:</b> Windows 10/11, macOS (Apple Silicon / Intel), Linux (Ubuntu 20.04+).", bullet_style))
    story.append(Paragraph("• <b>Процессор:</b> 2-ядерный CPU с поддержкой AVX2 (рекомендуется 4 ядра и выше).", bullet_style))
    story.append(Paragraph("• <b>Оперативная память:</b> минимум 4 ГБ (рекомендуется 8–16 ГБ при работе с локальной Ollama LLM).", bullet_style))
    story.append(Paragraph("• <b>Дисковое пространство:</b> 1.5 ГБ свободного места (без учета весов больших моделей LLM).", bullet_style))

    story.append(Paragraph("15.2. Пошаговая инструкция по развертыванию", h2_style))
    story.append(Paragraph("<b>Шаг 1. Клонирование репозитория и переход в директорию:</b>", h3_style))
    story.append(Paragraph("<pre>cd \"c:\\831-71\\MO kursovaya\"</pre>", code_style))

    story.append(Paragraph("<b>Шаг 2. Установка зависимостей Python:</b>", h3_style))
    story.append(Paragraph("<pre>pip install -r VEYRA/requirements.txt</pre>", code_style))

    story.append(Paragraph("<b>Шаг 3. Запуск веб-сервера (вариант в 1 клик для Windows):</b>", h3_style))
    story.append(Paragraph("Кликните дважды на файл <code>VEYRA/start_server.bat</code>. Скрипт инициализирует базу данных SQLite, загрузит модели и автоматически откроет в браузере страницу <code>http://127.0.0.1:8000</code>.", body_style))

    story.append(Paragraph("<b>Шаг 4. Запуск из терминала:</b>", h3_style))
    story.append(Paragraph("<pre>python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload</pre>", code_style))

    story.append(Paragraph("<b>Шаг 5. Режим разработки Frontend (при необходимости правок React):</b>", h3_style))
    story.append(Paragraph("<pre>cd VEYRA/frontend\nnpm install\nnpm run dev</pre>", code_style))
    story.append(Paragraph("Приложение Vite откроется по адресу <code>http://localhost:5173</code> с автоматическим проксированием API-запросов на порт 8000.", body_style))

    story.append(Paragraph("15.3. Настройка Ollama для AI-ассистента", h2_style))
    story.append(Paragraph("Для активации полного функционала локального AI-ассистента установите Ollama с официального сайта <code>https://ollama.ai</code> и скачайте компактную модель:", body_style))
    story.append(Paragraph("<pre>ollama run qwen2.5:1.5b</pre>", code_style))
    story.append(Paragraph("VEYRA автоматически обнаружит активную модель при открытии вкладки «AI-ассистент». Если Ollama не запущена, автоматически включится встроенный VEYRA Expert Engine.", body_style))

    story.append(Spacer(1, 10))

    # =========================================================================
    # ЧАСТЬ 16. ТЕСТИРОВАНИЕ И ОГРАНИЧЕНИЯ СИСТЕМЫ
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 16. ТЕСТИРОВАНИЕ И АКАДЕМИЧЕСКИЕ ОГРАНИЧЕНИЯ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("16.1. Автоматическое тестирование (Test Suite)", h2_style))
    story.append(Paragraph("В проекте реализован комплексный набор интеграционных тестов <code>VEYRA/tests/test_backend.py</code> на базе <code>fastapi.testclient.TestClient</code>:", body_style))
    story.append(Paragraph("• <code>test_system_status</code>: проверка статуса API, доступности моделей CatBoost, RF, LogReg [PASSED].", bullet_style))
    story.append(Paragraph("• <code>test_dashboard_stats</code>: валидация расчета агрегированных портфельных метрик и гистограмм [PASSED].", bullet_style))
    story.append(Paragraph("• <code>test_model_analytics</code>: проверка корректности чтения артефактов ROC-кривых и матриц ошибок [PASSED].", bullet_style))
    story.append(Paragraph("• <code>test_single_scoring</code>: сквозной тест инференса единичной заявки, расчёта вероятности PD и генерации вектора SHAP-факторов [PASSED].", bullet_style))
    story.append(Paragraph("• <code>test_rag_search</code>: верификация работы TF-IDF индекса и косинусного поиска по документам базы знаний [PASSED].", bullet_style))
    story.append(Paragraph("• <code>test_history_list</code>: проверка пагинации и извлечения сохраненных записей из SQLite базы данных [PASSED].", bullet_style))

    story.append(Paragraph("16.2. Академические и практические ограничения системы", h2_style))
    story.append(Paragraph("Для объективной оценки научно-технической зрелости проекта необходимо зафиксировать следующие реальные ограничения:", body_style))
    story.append(Paragraph("1. <b>Специфика выборки:</b> датасет отражает потребительский кредитный рынок Тайваня 2005 года. При переносе системы в современный банк РФ потребуется переобучение на национальных кредитных историях с учетом данных НБКИ/ОКБ.", bullet_style))
    story.append(Paragraph("2. <b>Эвристический RAG:</b> текстовый поиск использует TF-IDF + косинусное сходство, что эффективно для локальных терминологических документов, но уступает плотным нейросетевым эмбеддингам (например, BGE-M3 / OpenAI text-embedding) на больших корпусах текстов.", bullet_style))
    story.append(Paragraph("3. <b>Статус прототипа:</b> система является учебным научно-исследовательским прототипом (TRL 5–6), готовым к академической защите, но требующим интеграции с АБС банка, криптографической защиты ПДн (152-ФЗ) и сертифицированных контуров безопасности для ввода в реальную промышленную эксплуатацию.", bullet_style))

    story.append(PageBreak())

    # =========================================================================
    # ЧАСТЬ 17. ЗАКЛЮЧЕНИЕ И БИБЛИОГРАФИЧЕСКИЙ СПИСОК
    # =========================================================================
    story.append(Paragraph("ЧАСТЬ 17. ЗАКЛЮЧЕНИЕ И БИБЛИОГРАФИЧЕСКИЙ СПИСОК", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=8))

    story.append(Paragraph("17.1. Итоги курсовой работы", h2_style))
    story.append(Paragraph("В ходе выполнения курсовой работы спроектирован, реализован и всесторонне верифицирован законченный программный комплекс <b>VEYRA</b> для интеллектуальной оценки кредитного риска. Все поставленные задачи решены в полном объеме:", body_style))
    story.append(Paragraph("• Подтверждена высокая эффективность градиентного бустинга <b>CatBoostClassifier (ROC-AUC 0.7782, Recall 62.09%)</b>, существенно превосходящего традиционные линейные модели кредитного скоринга.", bullet_style))
    story.append(Paragraph("• Решена проблема «черного ящика» машинного обучения за счет интеграции технологии <b>SHAP</b>, обеспечивающей математически обоснованную прозрачность каждого выданного решения.", bullet_style))
    story.append(Paragraph("• Разработана удобная среда кредитного аналитика, объединяющая быстрый скоринг, массовую обработку реестров, портфельный мониторинг и диалогового ассистента с базой знаний регламентов Базельского комитета.", bullet_style))

    story.append(Paragraph("17.2. Библиографический список источников и литературы", h2_style))
    biblio_items = [
        "1. Basel Committee on Banking Supervision. International Convergence of Capital Measurement and Capital Standards (Basel II / Basel III) // Bank for International Settlements, Basel, Switzerland, 2006–2017.",
        "2. Yeh I-Cheng, Lien Che-hui. The comparisons of data mining techniques for the predictive accuracy of probability of default of credit card clients // Expert Systems with Applications, Vol. 36, No. 2, 2009. — P. 2473–2480.",
        "3. Lundberg Scott M., Lee Su-In. A Unified Approach to Interpreting Model Predictions (SHAP) // Advances in Neural Information Processing Systems 30 (NeurIPS 2017). — P. 4765–4774.",
        "4. Prokhorenkova Liudmila, Gusev Gleb, Vorobev Aleksandr et al. CatBoost: unbiased boosting with categorical features // Advances in Neural Information Processing Systems 31 (NeurIPS 2018). — P. 6638–6648.",
        "5. Breiman Leo. Random Forests // Machine Learning, Vol. 45, No. 1, 2001. — P. 5–32.",
        "6. Pedregosa F., Varoquaux G., Gramfort A. et al. Scikit-learn: Machine Learning in Python // Journal of Machine Learning Research, Vol. 12, 2011. — P. 2825–2830.",
        "7. Tiangolo S. FastAPI: High-performance, easy to learn, fast to code, ready for production // tiangolo.com/fastapi, 2018–2026.",
        "8. Lewis Patrick, Perez Ethan, Piktus Aleksandra et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks // NeurIPS 2020. — P. 9459–9474.",
        "9. Qwen Team. Qwen2.5: A Foundation Language Model Suite // Alibaba Group, 2024.",
        "10. Cabello R. Three.js: JavaScript 3D Library // threejs.org, 2010–2026.",
    ]
    for b in biblio_items:
        story.append(Paragraph(b, bullet_style))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0f172a"), spaceAfter=10))
    story.append(Paragraph("<b>КОНЕЦ ТЕХНИЧЕСКОЙ ДОКУМЕНТАЦИИ VEYRA 1.0.0</b>", ParagraphStyle('End', fontName='Arial-Bold', fontSize=9, alignment=1, textColor=colors.HexColor('#64748b'))))

    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF successfully generated at: {PDF_OUTPUT_PATH}")

if __name__ == "__main__":
    print("Generating VEYRA PDF documentation...")
    build_pdf_document()
    print("PDF documentation generated successfully!")
