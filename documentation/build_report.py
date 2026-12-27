"""Build the A4 research report from approved outputs. Run after figures.py."""
from pathlib import Path
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
import pandas as pd
import json
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'assets/portfolio'
T=ROOT/'outputs/tables'
F=T/'phase3'
L=ROOT/'outputs/metrics/phase4'
N='13334C'
G='006C66'
GRAY='415E70'
D=Document()
D.core_properties.title='Hotel Room Pricing'
D.core_properties.author='sorravithj'
D.core_properties.subject='Historical booking rates, seasonal comparisons and validation'
S=D.sections[0]
S.page_height=Cm(29.7)
S.page_width=Cm(21)
S.top_margin=Cm(2.15)
S.bottom_margin=Cm(2.05)
S.left_margin=S.right_margin=Cm(2.15)
S.header_distance=S.footer_distance=Cm(1.03)
S.different_first_page_header_footer=True
color=RGBColor.from_string
for style,size,face,ink in [('Normal',11,'Calibri',N),('Title',40,'Cambria',N),('Heading 1',24,'Cambria',N),('Heading 2',15,'Cambria',G),('Caption',10,'Calibri',GRAY)]:
    s=D.styles[style]
    s.font.name=face
    s.font.size=Pt(size)
    s.font.color.rgb=color(ink)
    s.font.italic=False
    for font in s.element.xpath('./w:rPr/w:rFonts'):
        for key in list(font.attrib):
            if 'theme' in key.lower():
                del font.attrib[key]
    for border in s.element.xpath('./w:pPr/w:pBdr'):
        border.getparent().remove(border)
    fmt=s.paragraph_format
    fmt.space_after=Pt(7)
    fmt.space_before=Pt(9 if style=='Heading 2' else 0)
    fmt.line_spacing=1.12
    fmt.keep_with_next=style.startswith('Heading')


def style(r,size,ink=N,bold=False):
    r.font.name='Calibri'
    r.font.size=Pt(size)
    r.font.color.rgb=color(ink)
    r.bold=bold
    return r


def field(p,name,default='1'):
    a=OxmlElement('w:fldSimple')
    a.set(qn('w:instr'),name)
    r=OxmlElement('w:r')
    t=OxmlElement('w:t')
    t.text=default
    r.append(t)
    a.append(r)
    p._p.append(a)


style(S.header.paragraphs[0].add_run('HOTEL ROOM PRICING                                       REVENUE MANAGEMENT RESEARCH'),9,G,True)
f=S.footer.paragraphs[0]
style(f.add_run('Hotel Room Pricing     /     Historical booking study'),9,GRAY)
f.paragraph_format.tab_stops.add_tab_stop(Cm(15.5))
f.add_run('\t')
field(f,'PAGE')
fig_no=tab_no=0
page_no=1
sections=[]


def page(k,title):
    global page_no
    page_no+=1
    q=D.add_paragraph()
    q.paragraph_format.page_break_before=True
    q.paragraph_format.keep_with_next=True
    style(q.add_run(k.upper()),10,G,True)
    hd=D.add_heading(title,1)
    anchor=OxmlElement('w:bookmarkStart')
    anchor.set(qn('w:id'),str(page_no))
    anchor.set(qn('w:name'),f'Section{page_no}')
    hd._p.append(anchor)
    end=OxmlElement('w:bookmarkEnd')
    end.set(qn('w:id'),str(page_no))
    hd._p.append(end)
    sections.append((page_no,title))


def h(s):
    D.add_heading(s,2)


def p(s):
    return D.add_paragraph(s)


def block(title,body):
    h(title)
    p(body)


def note(s):
    q=D.add_paragraph(style='Caption')
    q.paragraph_format.keep_with_next=False
    q.add_run(s)


def link(q,title,url):
    a=OxmlElement('w:hyperlink')
    a.set(qn('r:id'),q.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r')
    props=OxmlElement('w:rPr')
    for key,v in [('color',G),('u','single')]:
        el=OxmlElement('w:'+key)
        el.set(qn('w:val'),v)
        props.append(el)
    r.append(props)
    t=OxmlElement('w:t')
    t.text=title
    r.append(t)
    a.append(r)
    q._p.append(a)


def img(name,title,story,width=16.65):
    global fig_no
    fig_no+=1
    q=D.add_paragraph()
    q.alignment=Align.CENTER
    q.paragraph_format.keep_with_next=True
    q.paragraph_format.space_after=Pt(3)
    im=q.add_run().add_picture(str(A/(name+'.png')),width=Cm(width))
    im._inline.docPr.set('descr',story)
    cap=D.add_paragraph(style='Caption')
    cap.paragraph_format.keep_with_next=False
    style(cap.add_run(f'Figure {fig_no}. {title}. '),10,G,True)
    cap.add_run(story)


def table(title,heads,rows,widths,why,numeric=(),size=10):
    global tab_no
    tab_no+=1
    q=D.add_paragraph()
    q.paragraph_format.keep_with_next=True
    style(q.add_run(f'Table {tab_no}. {title}'),10.5,G,True)
    t=D.add_table(rows=0,cols=len(heads))
    t.autofit=False
    for col,w in zip(t.columns,widths):
        col.width=Cm(16.6*w/sum(widths))
    for i,v in enumerate([heads,*rows]):
        row=t.add_row()
        props=row._tr.get_or_add_trPr()
        props.append(OxmlElement('w:cantSplit'))
        if not i:
            props.append(OxmlElement('w:tblHeader'))
        for j,(c,val,w) in enumerate(zip(row.cells,v,widths,strict=True)):
            c.width=Cm(16.6*w/sum(widths))
            sh=OxmlElement('w:shd')
            sh.set(qn('w:fill'),N if i==0 else ('EAF2F3' if i%2 else 'F6F8FA'))
            c._tc.get_or_add_tcPr().append(sh)
            q=c.paragraphs[0]
            q.paragraph_format.space_before=Pt(4)
            q.paragraph_format.space_after=Pt(4)
            q.paragraph_format.line_spacing=1.02
            q.paragraph_format.keep_with_next=not i
            if j in numeric:
                q.alignment=Align.RIGHT
            style(q.add_run(str(val)),size,N if i else 'FFFFFF',not i)
    note(why)


def glossary(term,body):
    q=D.add_paragraph()
    style(q.add_run(term+'. '),11,G,True)
    q.add_run(body)


# Cover
q=D.add_paragraph()
q.paragraph_format.space_before=Pt(65)
style(q.add_run('DATA SCIENCE AND BUSINESS INTELLIGENCE'),11,G,True)
D.add_paragraph('Hotel Room Pricing',style='Title')
style(D.add_paragraph().add_run('Uncovering the Drivers of Hotel Room Pricing Through Statistical Analysis and Machine Learning'),18,N)
q=D.add_paragraph()
q.paragraph_format.space_before=Pt(34)
style(q.add_run('Two properties, two seasonal patterns'),15,G,True)
p('The city property led in ten months. The resort overtook it in July and August. The size of that reversal makes a single seasonal pricing calendar a poor starting point for these hotels.')
img('seasonal','Average nightly rates by arrival month','Each of the 48,860 eligible development bookings counts once. Months pool available observations from July 2015 through December 2016. The units are those in the source file.')
style(D.add_paragraph().add_run('sorravithj     /     Portfolio research report     /     December 2026'),10,GRAY)
page('Executive summary','Review summer rates separately')
p('The two properties followed different seasonal patterns even after comparing similar bookings. For the resort, the estimated difference between August and January was 126.96 nightly rate units. For the city it was 30.94. Revenue teams should review each property against its own calendar before changing room or channel policies.')
table('Three decisions supported by the study',['Decision','Evidence','What to check first'],[
['Plan by property','The raw resort gap versus city changes from −30.89 in January to +63.17 in August.','Compare remaining rooms, booking pace and local events for each month.'],
['Audit the product mix','At the city site, room D averages 15.39 above A after adjustment.','Check amenities, occupancy rules and room availability before changing the price ladder.'],
['Limit model use','Later bookings cost 27.99 more on average than the model estimated.','Run a prospective comparison against simple seasonal medians.']], [3,5,5],'Differences use the original nightly rate units. The file does not confirm the currency.')
block('What explains the difference?','The property and month combination, reserved product, meal plan, party size and commercial segment all help distinguish rates. The apparent returning-guest gap shrank from −28.60 to −7.43 after accounting for observed booking characteristics. Unrecorded contracts could explain some of the remainder.')
block('What can be predicted?','On 21,998 later bookings, the gradient boosting model missed by 36.84 units on average in absolute terms. A simple property-month median missed by 38.13. The model improved on that benchmark by just 3.37% and substantially underestimated high rates.')
block('How far can these findings travel?','The study covers one resort and one city property. Differences could reflect their location, inventory or management. Historical bookings alone cannot tell us how demand would change at another price. The simulator illustrates past patterns and should never authorize a live quote.')

page('Reader guide','Contents')
p('For a management review, start with the executive summary, seasonal comparisons and proposed actions. For technical review, follow the eight steps and check the supporting calculations in the numbered notebooks.')
toc=[]
for label in ['Executive summary','Step 1    Business Problem','Step 2    Data Preparation','Step 3    Exploratory Data Analysis','Step 4    Statistical Testing','Step 5    Multiple Linear Regression','Step 6    Machine Learning','Step 7    Interactive Price Simulator and Streamlit Application','Step 8    Business Recommendations','Conclusions and research limits','Technical glossary','References and acknowledgments','Appendix A    Reproduction and verification','Appendix B    Evidence and deployment']:
    q=D.add_paragraph()
    q.paragraph_format.space_after=Pt(9)
    q.paragraph_format.tab_stops.add_tab_stop(Cm(15.45))
    style(q.add_run(label),11,N,True)
    q.add_run('\t')
    toc.append(q)
block('How to read the numbers','Average daily rate (ADR) is a nightly measure. The report gives each booking equal weight. Differences are first group minus second unless a comparison says otherwise. A positive error in the residual chart means the estimate was too low. In the model score table a negative bias means the same thing.')
note('The detailed tables, statistical code and interactive charts accompany this report. Source references appear on the references page.')

page('Step 1    Business Problem','What drives hotel room pricing?')
p('A higher rate can signal a busier season, a different room or a package that includes meals. A revenue manager needs to know which comparisons are fair. A distribution manager also needs commissions and costs before concluding that one channel is better.')
q=p('The original study by Antonio, de Almeida and Nunes, ')
link(q,'Hotel booking demand datasets','https://doi.org/10.1016/j.dib.2018.11.126')
q.add_run(', defines ADR as lodging transactions divided by stay nights. For example, a three-night booking with 300 in lodging transactions has ADR of 100. That illustration assumes consistent posting. A canceled record does not establish that the property collected its recorded rate.')
table('Research questions and analytical approach',['Question','Approach','Decision supported'],[
['What happened?','Describe rates with medians, means, ranges and monthly profiles.','Choose a relevant benchmark.'],
['Where do differences arise?','Compare rooms, dates, channels and parties within properties.','Locate differences worth auditing.'],
['Which gaps persist?','Test mean differences and fit a model that accounts for several attributes together.','Separate a raw comparison from an adjusted comparison.'],
['Can the pattern generalize?','Train on earlier observations and score later arrivals against historical benchmarks.','Decide whether to trial an estimator.']], [3,5,4],'The first two questions describe the observed data. The last two require different populations and evaluation rules.')
block('Outcome and candidate inputs','ADR is the dependent variable, the quantity being explained. Independent variables are the inputs considered, including property, arrival month, room code, party and booking terms. The name does not imply those inputs are statistically independent.')
block('Success criteria','The study must account for every source row, quantify uncertainty, preserve later dates for evaluation and explain when estimates fail. A low probability under a statistical model does not establish commercial value. Management must specify the smallest worthwhile gap using costs and operational constraints.')

page('Step 2    Data Preparation','From 119,390 records to usable stays')
p('The source contains 79,330 city and 40,060 resort bookings scheduled from 1 July 2015 to 31 August 2017. Its 32 fields include 75,166 checkouts, 43,017 cancellations and 1,207 no-shows. Only 2016 contains a full calendar year.')
ledger=pd.read_csv(T/'cleaning.csv')
table('Sequential cleaning ledger in bookings',['Rule retained','Before','Removed','After'],[[r.rule,f'{r.before:,}',f'{r.removed:,}',f'{r.after:,}'] for r in ledger.itertuples()],[6,3,3,3],'Each row starts from the preceding remainder. The prediction population stops before the checkout condition. The original CSV remains unchanged.',[1,2,3])
block('Why the denominator matters','A zero-night stay lacks a meaningful rate denominator. A positive party total requires known counts. A negative rate could be a correction. Complimentary terms and other zero rates fall outside the positive-rate question. Checkout is a proxy for a completed stay and does not guarantee payment.')
table('Data quality checks before exclusions',['Source flag','Rows','Treatment'],[
['Zero ADR','1,959','Investigate separately from positive prices.'],
['Additional exact matches','31,994','Preserve possible group reservations.'],
['Unknown children','4','Carry unknown status into total party size.'],
['Unknown country','488','Exclude country from predictive inputs.'],
['No agency or company','16,340 / 112,593','Preserve each as an inapplicable category.'],
['Departure mismatch','27','Retain and check sensitivity.']], [4,3,6],'Flags can overlap. For example, only 1,165 zeros remain when the positive-price screen is applied.',[1])
block('Review extreme observations','The middle half of source rates runs from 69.29 to 126.00. Extending the range by 1.5 times its width on both sides flags 3,793 observations. The minimum of −6.38 passes that statistical rule, illustrating why sign checks matter. The 5,400 maximum belongs to a canceled booking.')

page('Step 2    Data Preparation','Two populations serve different decisions')
p('The explanation asks how rates differ among eligible checkouts. Prediction asks how accurately a recorded positive rate can be estimated for an arrival. Selecting future checkouts before prediction would give the estimator knowledge of an outcome it could not yet observe.')
table('How the analysis populations relate',['Purpose','Rows','Boundary'],[
['Eligible checkouts','73,388','All dates after the five screens.'],
['Exploration and testing','48,860','Through December 2016.'],
['Adjusted comparisons','48,850','Excludes three sparse property and room cells.'],
['Prediction population','117,395','All positive eligible bookings, including cancellations.'],
['Final fit','95,000','Arrival and last status before 1 May 2017.'],
['Final evaluation','21,998','May through August 2017.']], [4.5,2.5,7],'The populations overlap. Another 397 pre-May arrivals had final status on or after May 1 and were unavailable to the final fit.',[1])
block('Features describe the stay','The preparation module adds weekday and weekend nights for total stay length. Weekend share divides Saturday and Sunday nights by that total. Adults, children and babies sum to party size. The family indicator records children or babies without assuming relationships. Month defines meteorological season. Undefined meal and SC share the no-package convention.')
block('Guard against information leakage','Leakage occurs when a prediction uses information unavailable at the decision time. Arrival minus lead days estimates entry. Changes near arrival mean the original quote cannot be reconstructed. Exclude status, assignments, amendments and rate-derived fields. Use only property, month, weekday and advance notice for the arrival-stage benchmark.')
block('Sensitivity to the cleaning choices','Using pandas, the code creates masks before any sequential screen and recomputes one alternative at a time. The development mean of 96.97 falls to 95.51 with eligible zero rates, rises to 98.90 with one booking per exact pattern and falls to 95.24 without the top one percent. None proves which duplicate-looking rows are errors.')


page('Step 3    Exploratory Data Analysis','The pooled average hides a reversal')
p('The 48,860 eligible development checkouts averaged 96.97. The median was 89.75, meaning half of bookings were at or below that rate. The middle half ranged from 66 to 118. A long upper tail reached 508 and pulled the mean above the median.')
table('Development ADR by property',['Property','Bookings','Mean','Median','Std. deviation'],[
['City','29,561','102.82','96.00','34.53'],['Resort','19,299','88.01','70.00','54.18']],[3,3,2,2,3],'Standard deviation measures spread around the mean in nightly units. Resort rates varied more even though the typical booking was cheaper.',[1,2,3,4])
block('Compare the same dates','In January 2016 the city averaged 77.91 against 47.02 at the resort. In August 2016 those means were 123.43 and 189.47. Comparing July through December across years, the city rose from 92.09 to 113.31 while the resort rose from 92.24 to 105.83. Different booking mixes remain possible even when months align.')
img('lead','Mean ADR by advance notice','Same-day and very early bookings both averaged less than arrivals booked 8–30 days ahead. A constant early-booking discount would miss that pattern.')
block('How the summaries were made','Pandas groups each booking once per comparison. Plotly displays counts, means, medians and distributions. Weekend-only bookings averaged 93.2 compared with 96.0 on weekdays. Four to seven nights averaged 99.3 versus 90.6 for one night. Duration, party and season can vary together.')

page('Step 3    Exploratory Data Analysis','Which guests and products differ?')
table('Observed booking differences before adjustment',['Comparison','First mean','Second mean','Interpretation'],[
['City D versus A','123.15','95.45','Compare codes within a property.'],
['Resort D versus A','96.89','72.74','Check product mapping first.'],
['With minors versus others','142.09','93.23','Party size and room choice can differ.'],
['Returning versus others','69.29','97.89','Review negotiated terms.'],
['Direct versus Online TA','110.6','109.2','These are market segments.'],
['Half board versus breakfast','112.6','94.1','A package includes extra services.']],[4.3,2.3,2.5,5],'Means are in nightly source units. The room letters do not establish relative quality. TA refers to travel agents.',[1,2])
block('Does earlier booking consistently predict a lower rate?','Pearson correlation summarizes how closely two quantities follow a straight line. Spearman compares the ranks instead. Both range from −1 to +1. A value near zero may still hide a curved relationship, such as the lead-time pattern on the previous page.')
co=pd.read_csv(T/'pearson.csv',index_col=0)
sp=pd.read_csv(T/'spearman.csv',index_col=0)
table('Correlation of each numerical feature with ADR',['Feature','Pearson','Spearman'],[[label,f'{co.loc[k,"adr"]:.3f}',f'{sp.loc[k,"adr"]:.3f}'] for label,k in [('Guests','guests'),('Lead days','lead_time'),('Nights','nights'),('Weekend share','weekend_share')]],[7,3,3],'Guest count is the clearest numerical association. The lead-time sign changes across measures. Neither coefficient describes a price response to a policy intervention.',[1,2])
block('What to test next','Use the same development period to investigate the property gap, returning status, party composition, room, segment and season. These questions arose from exploration. Testing them on the same records may exaggerate apparent certainty, even with multiple-comparison correction.')

page('Step 4    Statistical Testing','How reliable are the raw gaps?')
p('The null hypothesis for each two-group comparison is that the mean difference is zero. The two-sided alternative allows a difference in either direction. A p-value measures how unusual the observed statistic would be if the null and model assumptions held. We use a 5% threshold within each declared family of tests.')
block('Why Welch comparisons?','A median-centered Levene check compares distances from each group median. All six spread checks rejected equal variability. Welch’s t test divides the mean difference by its estimated sampling error, using each group’s own variance and sample size. SciPy calculates the statistic and approximate degrees of freedom, which determine the reference distribution.')
table('Two-group comparisons on development checkouts',['First minus second','Gap','Welch t','Degrees of freedom','Hedges’ g'],[
['City minus resort','+14.81','33.76','29,532.09','0.34'],['Returning minus other','−28.60','−28.89','1,702.18','−0.65'],['With minors minus other','+48.86','50.07','4,039.51','1.16']],[5,2,2,3,2.3],'All three adjusted p-values are below 0.001. Hedges’ g divides each gap by a pooled standard deviation with a small-sample correction. The gap itself is in ADR units.',[1,2,3,4])
block('Do shared dates change confidence?','Bookings arriving together may share events and inventory pressure. Statsmodels allows correlated errors within each of 550 arrival dates. A second check resamples whole calendar weeks 3,000 times with seed 42. This bootstrap preserves within-week relationships but assumes weeks can be resampled despite seasonal structure.')
table('Pointwise 95% intervals for mean differences in ADR',['Comparison','Arrival-date clusters','Week bootstrap'],[
['City minus resort','11.14 to 18.47','6.01 to 22.47'],['Returning minus other','−31.63 to −25.57','−32.49 to −24.36'],['With minors minus other','46.16 to 51.56','43.64 to 53.22']],[5,4,4],'The city interval widens substantially when resampling weeks. The signs persist. Repeated parties across dates may still violate independence.',[1,2])
p('Large samples help stabilize group means, but a formal normality test can detect slight departures that matter little in practice. Inspect group counts, skew, spread and time dependence alongside the test.')

page('Step 4    Statistical Testing','When does the property gap change?')
p('A two-factor analysis of variance compares property and calendar month together. The interaction asks whether the difference between properties changes across months. The null says all 11 extra monthly gaps are zero relative to January. The alternative allows at least one to differ.')
img('months','Resort minus city by calendar month','Dots show booking-weighted mean gaps. The lines are pointwise 95% intervals allowing shared arrival dates. Only July and August put the resort ahead. July–December pool two years.')
block('Test the interaction before the average gap','The joint cluster-robust F statistic is 153.84 with 11 and 549 degrees of freedom, adjusted p below 0.001. The interaction removes 18.61% of the variation left by a property-plus-month model. Each property-month cell has at least 738 observations.')
block('What a manager can use','A resort rate benchmark based on the city average would miss summer in particular. The estimated difference moves from −30.89 in January to +63.17 in August. All 12 monthly comparisons survive Holm correction within their group. The 2016-only August difference is larger because these pooled estimates also include August 2015.')
block('How multiplicity was handled','Holm’s method orders p-values from smallest to largest and compares them with progressively less restrictive thresholds. It controls the chance of at least one false rejection within a defined family. The seven main tests and 12 monthly comparisons are separate families. The displayed intervals describe single comparisons.')

page('Step 4    Statistical Testing','Which room and segment gaps stand out?')
p('For each set of categories, the null is that all means are equal. Welch analysis of variance (ANOVA) weights groups by their precision and allows unequal variances. A large F statistic signals that between-group differences are large relative to the expected sampling noise.')
table('Welch omnibus tests and descriptive effect sizes',['Grouping','F','Degrees of freedom','Eta squared'],[
['City rooms','1,366.21','5 and 1,007.77','28.22%'],['Resort rooms','537.80','6 and 1,465.64','18.50%'],['Market segments','1,362.65','6 and 492.49','12.28%']],[4,2.8,4.3,3],'All Holm-adjusted p-values are below 0.001. Eta squared is the fraction of raw variation between groups. These fractions refer to overlapping comparisons and cannot be added.',[1,2,3])
block('What happens after a joint test?','A joint result cannot identify the pairs that differ. The statsmodels follow-up tests compare pairs while grouping errors by arrival date. This preserves dependence that an independent-row comparison would miss. Of 57 pairs, 54 reject equal means after Holm adjustment.')
table('Three comparisons that remained uncertain',['First minus second','Mean gap','Adjusted p'],[
['Resort G minus C','+12.52','0.071'],['Online TA minus Direct','−1.38','0.216'],['Offline TA/TO minus Groups','+5.50','0.105']],[7,3,3],'A failure to reject does not establish equality. TA/TO includes travel agents and tour operators. Compare net contribution before changing distribution strategy.',[1,2])
block('How sparse cells affect the analysis','City C has five bookings, resort B has one and resort L has four. We retain them in the descriptive record and exclude them from room tests and the regression. Thirty records is a pragmatic display and support rule. It cannot guarantee comparability.')
block('Correlation checks','Eight tests compare linear and rank correlations with zero. Date-clustered standardized slopes offer a dependence check. Neither weekend comparison survives correction using these errors. Small lead and length correlations remain commercially hard to interpret, regardless of their p-values.')

page('Step 5    Multiple Linear Regression','Which gaps remain after adjustment?')
p('Regression estimates the average rate difference associated with one feature while holding the other modeled features fixed. Ordinary least squares chooses coefficients that minimize the sum of squared differences between observed and fitted rates. Each booking gets one vote.')
table('Model comparisons on the same 48,850 stays',['Specification','Terms¹','R²','Adjusted R²','Error scale'],[[r.model,int(r.parameters),f'{r.r2:.2%}',f'{r.adj_r2:.2%}',f'{r.rse:.2f}'] for r in pd.read_csv(F/'model_comparison.csv').itertuples()],[5,2,2,3,2.5],'¹ Parameter counts include the intercept. The error scale is the residual standard error in ADR units. Adjusted R² penalizes extra terms and measures historical fit.',[1,2,3,4])
block('What changed between specifications?','The additive model adds year, month, reserved codes within site, guest-count bands, family and repeat flags, segment, meal plan, customer arrangement, weekend share, lead time and nights. The next model permits a different monthly pattern for each property. Adjusted R² increases from 56.02% to 69.38%.')
block('Why the final specification?','The last model replaces straight timing terms with the logarithms of (lead days + 1) / 31 and nights / 3 plus their squares. This permits curvature and centers the comparison at 30 days and three nights. It has the lowest Akaike and Bayesian information criteria, 450,031 and 450,541. These measures penalize complexity, although correlated errors limit their interpretation.')
block('Is there evidence beyond a constant?','The joint test rejects all 57 slopes being zero together. The date-clustered F is 475.21 on 57 and 549 degrees of freedom, p below 0.001. Business-defined groups stay together. Automated stepwise selection would make the reported uncertainty harder to interpret.')
table('Classical decomposition of rate variation',['Source','Degrees of freedom','Sum of squares'],[
['Model','57','65,823,556.16'],['Residual','48,792','28,595,490.55'],['Total','48,849','94,419,046.71']],[4,4,5],'Sums of squares use squared rate units. The robust F above uses a separate covariance calculation, not this table’s classical mean-square ratio.',[1,2])

page('Step 5    Multiple Linear Regression','Read the calendar and property together')
img('adjusted','Adjusted rate profiles for a common scenario','Shading gives 95% date-clustered intervals for the fitted mean. The August–January difference is 126.96 at the resort and 30.94 in the city. Exact combinations may be rare.')
block('A reference booking makes the intercept useful','The baseline is January 2016 at the city property, room A, two guests without minors or a repeat flag, online travel agent segment, transient booking, breakfast, three weekday nights and 30 days of notice. The fitted mean is 82.32. A reference category supplies the starting level for each comparison.')
block('How to combine coefficients','The January resort gap is −36.50 for the reference room codes. The resort-by-August interaction adds 96.02 to that gap, producing an August difference of +59.52. Intervals for these combined estimates use the covariance between the terms. The same room letter can describe different products across sites.')
table('How much variation does each block account for?',['Block removed','Partial R²','What changes in the simpler model'],[
['Property by month','30.58%','The gap is forced to be constant.'],
['Room within site','12.10%','Room differences disappear.'],
['Meals','10.10%','Packages share a common rate.'],
['Market segment','9.93%','Commercial differences disappear.'],
['Party composition','7.22%','Guest mix is ignored.']], [4,2.7,7],'Each percentage measures the share of residual variation removed when that block returns. The reduced models differ. The percentages must not be summed.',[1])
p('The interaction alone has a robust F of 218.91 on 11 and 549 degrees of freedom. Its size and the reversal across seasons make property-specific calendar reviews a sensible first priority.')

page('Step 5    Multiple Linear Regression','A comparison can reverse direction')
img('contrasts','Adjusted scenarios in nightly units','Intervals allow related errors over 14 daily lags. The direct market segment spans zero. Lead and length contrasts combine both timing terms. They are specific to the stated endpoints.')
block('Family bookings illustrate the role of mix','Parties with children or babies average 48.86 more before adjustment. Within guest-count bands and the other controls, the fitted gap is −12.62. Larger parties and different products can change the direction of a pooled comparison. This is insufficient evidence for an automatic family discount.')
ov=pd.read_csv(F/'overlap.csv')
table('Exact party-size checks within comparable cells',['Guests','Shared cells','With minors','Others','Matched gap'],[[int(r.guests),int(r.cells),f'{int(r.family_n):,}',f'{int(r.other_n):,}',f'{r.gap:+.2f}'] for r in ov.itertuples()],[2,3,3,3,3],'Each cell shares site, room, year, month and party size. Include an adult and both comparison groups. Weight each gap by n₁n₀/(n₁+n₀), giving more influence to better-balanced cells.',[0,1,2,3,4])
p('The three-person comparison has the strongest overlap. For four guests, just 27 bookings without minors support the other side. The matched checks leave meal plans and other terms unmatched. The sign should not be generalized to every party.')
block('Distinguish route from segment','Direct versus Online TA segment is +0.46, with bounds −2.17 to +3.08. A separate model replaces segment with distribution route. Direct versus TA/TO route is +7.87. The comparison groups differ, and neither result measures profit.')

page('Step 5    Multiple Linear Regression','How much confidence should we place in the model?')
img('coefficients','Individual coefficients for selected indicators','These 95% intervals group shared date errors. Each coefficient compares one indicator with its own reference. The 14-day intervals on the previous page also allow dependence between dates.')
img('diagnostics','Checks on residual spread and normality','Left, error bars show one standard deviation around the mean residual in each fitted band. Right, the upper tail departs from the diagonal expected with normal errors.')
p('A residual is observed minus fitted ADR. The lowest band is underestimated by 12.54 on average. The variance check rejects constant spread (Breusch–Pagan statistic 3,467.79 on 57 degrees of freedom). RESET finds that squared and cubed fitted values add information (F 164.97, p below 0.001). Both findings point to limits in the equation.')
p('Daily mean errors correlate at 0.68 one day apart. Statsmodels compares leverage-adjusted HC3, arrival-date, weekly and 14-lag daily uncertainty. Robust errors change the intervals. They cannot correct the eight negative fitted rates or omitted variables.')


page('Step 6    Machine Learning','Can earlier bookings predict later rates?')
p('The model estimates positive recorded ADR at arrival. A team using historical records could plausibly know property, arrival month, weekday and lead time. Guest composition and room terms may have changed since entry. The four-feature restriction trades detail for a clearer decision point.')
table('Expanding chronological evaluation windows',['Scoring period','Fit rows','Late labels¹','Scored rows'],[
['Jul–Aug 2016','47,694','388','9,522'],['Sep–Oct 2016','57,232','372','11,445'],['Nov–Dec 2016','68,652','397','8,125'],['Jan–Apr 2017','76,786','388','17,826'],['May–Aug 2017','95,000','397','21,998']],[5,3,3,3],'¹ Earlier arrivals with final status on or after the scoring cutoff are withheld from that fit. The fourth window also excludes 397 outcomes unavailable by May 1. Each historical fold trains on all eligible earlier dates.',[1,2,3])
block('What counts as a fair comparison?','Cross-validation tests several historical windows to see how much performance moves over time. Earlier training sets expand. A random split would let later market conditions influence earlier estimates. The final four months remain outside model selection.')
block('How the pipeline works','A scikit-learn ColumnTransformer keeps processing inside each fit. It fills missing categories with the most frequent training value and converts categories into indicator columns. Unknown categories are ignored by the encoder. A separate simulator check rejects unsupported inputs. Lead days use the training median for gaps and training scale for standardization.')
block('How errors guide selection','Mean absolute error (MAE) averages the size of misses. Root mean squared error (RMSE) gives large misses more influence. Both use nightly units. The selection score gives equal weight to average historical MAE and the January–April validation MAE. The seasonal median supplies an extra check outside the competition.')
p('The earlier checkouts explain pricing mix. This task includes canceled bookings and fewer features. Comparing its future R² directly to the explanatory model’s in-sample R² would confound population, information and time.')

page('Step 6    Machine Learning','A small ensemble won a close comparison')
leader=pd.read_csv(L/'leaderboard.csv')
table('Candidate results in ascending selection score',['Model','CV MAE','CV SD','Validation','Score'],[[r.model,f'{r.cv_mae_mean:.2f}',f'{r.cv_mae_std:.2f}',f'{r.mae:.2f}',f'{r.score:.2f}'] for r in leader.itertuples()],[5.7,2.1,1.9,2.6,1.8],'CV SD is the standard deviation of MAE across three windows. Validation is MAE in January–April 2017. Lower scores are preferable. The tree is more stable, while boosting wins on the latest window.',[1,2,3,4],9.5)
block('Why test these alternatives?','Constant means and medians measure the value of adding inputs. Linear regression adds separate effects. Ridge limits large coefficients, Lasso can reduce some to zero and Elastic Net combines their penalties. Nearest neighbors averages 40 similar records. A tree splits the sample at thresholds. A forest averages 60 trees. Boosting adds small trees in sequence to reduce earlier errors.')
block('How complexity was controlled','Depth 6 versus 12 tested tree flexibility. Forests required 15 or 80 observations per leaf. Boosting compared 9 and 31 leaves under absolute and squared loss. Smaller trees and minimum leaf sizes limit overly specific rules. The canceled 5,400 record remained in training, making the loss comparison relevant.')
p('The winner used squared loss, 100 iterations, up to nine leaves per tree, 40 observations per leaf, learning rate 0.08 and seed 42. The validation fit took about 0.49 seconds locally. Its compressed final pipeline occupies 42,396 bytes.')

page('Step 6    Machine Learning','Where does the model get its signal?')
img('importance','Validation sensitivity to each original input','Each bar shows the increase in mean absolute error after shuffling one column eight times. Whiskers show one standard deviation across shuffles. Property and month dominate this restricted set.')
block('What the shuffling test measures','Scikit-learn permutes each original column before encoding. This moves its related indicators together while keeping the fitted model fixed. If error rises, the model relied on that input in this sample. Correlated inputs can hide or share importance. Shuffling can also create uncommon combinations.')
block('A seasonal check using partial dependence','Set a property and calendar month, keep the validation distribution of lead days and weekdays and average the estimates. This creates a partial dependence profile. At the resort the validation model moves from 52.27 in January to 175.46 in August. The city moves from 78.89 to 110.92. These averages differ from the final simulator’s individual examples.')
block('What the model still misses','Averaging hides high-demand events and unusually expensive rooms. The training MAE was 23.02 against recent validation MAE of 20.04. The apparently better validation performance could reflect season. Earlier July–August 2016 MAE reached 42.80. A summer comparison is essential before using the model.')
block('Why stop here?','With four inputs, permutation and scenario profiles directly address the business questions. More complex attribution, kernel models and neural networks were deferred. The next gain to investigate is better information at the booking decision, including demand, inventory and verified product terms.')

page('Step 6    Machine Learning','Summer rates outran the estimates')
test=json.loads((L/'test.json').read_text())
table('May–August 2017 test results for 21,998 bookings',['Method','MAE','RMSE','R²','Bias'],[[r['model'],f"{r['mae']:.2f}",f"{r['rmse']:.2f}",f"{r['r2']:.3f}",f"{r['bias']:+.2f}"] for r in test['overall']],[6,2,2,2,2],'Bias is estimate minus observation. Negative bias means underestimation. A negative R² means more squared error than the evaluated period’s own mean. Only R² is unitless.',[1,2,3,4])
img('errors','Where historical estimates missed','Each colored square groups bookings in ten-unit bins. Darker squares contain more records. The diagonal represents agreement. The histogram uses observed minus fitted values, so a positive residual corresponds to underestimation.')
block('How large is the miss?','The model’s absolute error was 3.37% below the prior property-month median benchmark. The typical absolute error, measured by its median, was 26.60. One in ten exceeded about 82.58. These errors describe this sample. They cannot guarantee a future range for any guest.')
block('Who is most exposed?','Mean absolute error was 34.36 at the city property and 42.25 at the resort. For 4,331 records at or above 175, MAE rose to 85.12. The simpler seasonal benchmark won below 125. These outcome groups are for diagnosis after evaluation and cannot select a model before observing a price.')
p('The fitted pipeline and leaderboard were locked before the single final evaluation. No subsequent calibration or model selection used the test outcomes.')

page('Step 7    Interactive Price Simulator and Streamlit Application','From evidence to a booking scenario')
img('overview','The local Streamlit overview','The landing page introduces the two properties, historical populations and the seasonal crossover. The chapter menu follows the eight analytical steps. The development median and final test error describe different samples.')
block('How to explore the case','Open the preparation chapter to trace the sample sizes. In the local exploration page, combine property, date, room and booking filters. A January plus summer selection returns no checkouts. Reset the controls to recover the full development sample. Never interpret the separate statistical tables as recalculated for that selection.')
block('A portable review view','When the private booking file is absent, the application uses precomputed property summaries. Readers can compare one characteristic at a time. Groups below 30 bookings are omitted from that view. The model and analytical tables are loaded from saved files. Opening a page never initiates training.')
block('What the simulator accepts','Choose a property and an arrival between 1 July 2015 and 31 August 2017. The date supplies month and weekday. Enter 0–709 lead days and 1–69 nights. A warning identifies unusual lead ranges and long stays. Year and length do not enter the nightly model.')

page('Step 7    Interactive Price Simulator and Streamlit Application','Two Mondays at the resort')
p('Scenario A arrives on 11 January 2016 and B on 8 August 2016. Both stays have 30 days of notice and three nights. This comparison holds weekday, property and booking lead fixed and changes month.')
img('comparison','Side-by-side estimates from the frozen model','The two median benchmarks are 48.00 and 176.00. The pipeline estimates 55.58 and 192.93 per night. The seasonal difference reflects model behavior for these inputs.')
table('Default stay comparison in source units',['Scenario','Nightly ADR','Three-night total'],[
['A, January','55.58','166.74'],['B, August','192.93','578.78'],['Difference, B minus A','+137.35','+412.04']],[6,3,4],'The percentage change is 247.1% relative to A. Totals multiply unrounded estimates by nights. The illustration assumes one rate throughout the stay and omits separate fees.',[1,2])
block('Validation and safeguards','Notebook 07 checks the direct pipeline against the interface, reverses the comparison, tests equal stays and rejects non-integer or unsupported inputs. Changing only nights changes the total. An input within the observed range can still describe a rare combination. A validated prediction interval would need additional calibration and testing.')

page('Step 8    Business Recommendations','Start with inventory and product mix')
reg=pd.read_csv(T/'action_register.csv')
def decision(i):
    r=reg.iloc[i]
    h(f'{i+1}. '+r.Area)
    p(r.Issue+' '+r.Evidence.replace(' · ','. ')+' '+r.Meaning)
    glossary('Proposed action',r.Action+' '+r['Potential benefit'])
    glossary('Risk and evidence needed',r.Risk+' Collect evidence on '+r['Validation data'][0].lower()+r['Validation data'][1:])
p('Start with comparisons managers can validate against inventory and contract records. The intervals in parentheses are pointwise 95% bounds for adjusted rate differences using the 14-day uncertainty check.')
for i in range(3):
    decision(i)
note('The first two actions concern availability and product mapping. The third requires an accurate way to recognize returning customers across stays. No financial return has been estimated.')

page('Step 8    Business Recommendations','Evaluate distribution and offer terms')
p('A room rate alone cannot establish profit. Test commercial policies by comparing equivalent offers, collecting the costs of serving them and tracking what happens to occupancy.')
for i in range(3,6):
    decision(i)
note('A change in forecast error is not a change in revenue. Record the comparison period and the decision threshold before launching a pilot.')

page('Conclusions and research limits','What drives hotel room pricing?')
p('At these two properties, the clearest pattern is how the calendar and property interact. The overall city premium masks a summer reversal. Room code, meal package, party composition, segment and advance notice distinguish additional variation among comparable bookings.')
img('summer','Later monthly rates and the frozen estimator','Each mean covers all eligible positive-rate bookings in that 2017 month. The average shortfall increased from 22.02 in May to 38.00 in August. These comparisons include canceled bookings.')
block('Why a historical explanation can coexist with poor forecasts','The explanatory model accounts for about 69.7% of observed variation in its development checkouts. The four-input model achieved a test R² of 0.049 on a later, broader population. Mean ADR in May–August rose from 118.87 in 2016 to 137.84 in 2017. That shift can reflect both market conditions and the mix of bookings.')
block('Next study','Collect offer-time records, refusals, booked capacity, competitor offers, property ratings, holidays and local events. Record commissions, package costs and cancellations. Decide the smallest worthwhile net change before running a pilot. Use another season to compare the frozen benchmark with any revised model.')
block('What remains unknown','There is no reliable record of what a guest would have bought at a different price. The file spans two properties and a single complete calendar year. Country, location and hotel policy can vary with customer mix. Generalization to another hotel requires local evidence.')


page('Technical glossary','Reading statistical evidence')
for term,body in [
('Null hypothesis','A precise starting claim. For the property comparison it states that the two population means are equal. The alternative allows a difference.'),
('P-value','The probability of a statistic at least as extreme as the observed one under the null and test assumptions. It does not give the probability the null is true.'),
('Statistical significance','A decision that the p-value meets the chosen threshold, here 5% with family-specific correction. Very small differences can pass in a large sample.'),
('Practical significance','Whether a change could justify action after costs, risk and uncertainty. A gap of 0.46 without commission data does not settle channel strategy.'),
('Confidence interval','An estimation procedure that would cover the underlying parameter in 95% of repeated samples under the assumptions. The city D versus A interval runs from 13.18 to 17.60 using the time-sensitive check.'),
('Effect size','The magnitude of a difference. Hedges’ g uses pooled standard deviation units. The city gap is 14.81 nightly units or roughly 0.34 pooled deviations.'),
('ANOVA','Analysis of variance asks whether group differences are large compared with variation within groups. Follow-up comparisons identify specific pairs.'),
('Interaction','One relationship changes with another characteristic. The resort versus city gap changes by month, so a single annual difference is incomplete.'),
('Coefficient and reference category','A coefficient is a fitted change per unit of an input, or a difference from an omitted category. City room D is compared with A within the city property.'),
('Residual and homoscedasticity','A residual equals actual minus fitted. Homoscedasticity means stable error spread at different fitted levels. Larger errors at high rates violate this assumption.'),
('Standard error','A measure of sampling uncertainty in an estimate. Clustered calculations allow related bookings to share shocks. An interval combines that uncertainty with a reference distribution.'),
('Degrees of freedom','The independent information available for an estimate or test. A date-clustered comparison uses 549 reference degrees of freedom from 550 dates.')]:
    glossary(term,body)

page('Technical glossary','Reading models and forecasts')
for term,body in [
('Multicollinearity and VIF','Overlapping inputs can make an individual estimate unstable. Variance inflation factor is 1 / (1 − R²) when the column is regressed on the others. Property VIF reaches 29.55 alongside its interactions. Read combined contrasts.'),
('Cook’s distance','A measure of how much the model could move if one row were removed. Screening above 4 divided by the sample size flagged 2,584 observations. The primary fit retains them.'),
('R² and adjusted R²','R² equals one minus residual squared error divided by total squared deviation from the mean. Adjusted R² penalizes additional coefficients. A high development value cannot guarantee later accuracy.'),
('Regularization','A penalty on model complexity. Ridge penalizes squared coefficients. Lasso uses absolute values and can shrink coefficients to zero. This can reduce sensitivity to noise.'),
('Cross-validation','Repeated evaluation on data excluded from each fit. Here each scoring period follows its own training history, allowing a check on seasonal stability.'),
('Hyperparameter','A modeling choice set before fitting, such as the nine-leaf limit. Candidates were compared using development windows only.'),
('Overfitting and underfitting','Overfitting captures patterns too specific to training. Underfitting misses structure such as a seasonal crossover. Check training gaps alongside changes in the data distribution.'),
('MAE and RMSE','MAE is the mean of absolute errors. RMSE is the square root of mean squared errors. Test values of 36.84 and 49.79 show the impact of larger misses.'),
('Feature importance','A measure of reliance on an input. Here the change in validation MAE when shuffling month was 4.13. This cannot establish a causal impact.'),
('Data leakage','Information from the future or evaluation set influences a prediction. For example, final cancellation status can reveal a later outcome. It is excluded from model inputs.'),
('Prediction interval','A range calibrated to cover an individual future outcome at a target frequency. The figures for adjusted means answer a different question. This study did not establish individual coverage.'),
('Bias','Mean prediction minus observed rate. The final value of −27.99 means the model tended to underestimate the recorded ADR.')]:
    glossary(term,body)

page('References and acknowledgments','Data provenance and methods')
h('Original research')
q=p('Antonio, N., A. de Almeida and L. Nunes. 2019. “Hotel booking demand datasets.” Data in Brief 22, 41–49. ')
link(q,'DOI 10.1016/j.dib.2018.11.126','https://doi.org/10.1016/j.dib.2018.11.126')
p('The authors documented the two hotel systems, anonymized categories, booking outcomes, rate definition and timing of historical changes. Table 1 supplies the variable conventions used in this study. The local combined file matches the documented hotel counts and period. Matching those features cannot establish the complete distribution history.')
q=p('The article carries a ')
link(q,'Creative Commons Attribution 4.0 license','https://creativecommons.org/licenses/by/4.0/')
q.add_run('. The supplied combined file has no accompanying distributor record. Raw and row-level processed files remain outside the proposed public repository pending confirmation of terms.')
h('Analytical references')
for text,desc,url in [
('SciPy statistical tests','Welch comparisons, spread checks and correlation calculations.','https://docs.scipy.org/doc/scipy/reference/stats.html'),
('Statsmodels regression','Least squares, robust covariance, joint tests and residual diagnostics.','https://www.statsmodels.org/stable/regression.html'),
('Scikit-learn user guide','Preprocessing pipelines, ensembles, model selection, error metrics and permutation importance.','https://scikit-learn.org/stable/user_guide.html'),
('Pandas documentation','Typed data, grouped summaries and Parquet interchange.','https://pandas.pydata.org/docs/'),
('Plotly for Python','Interactive chart construction and local HTML exhibits.','https://plotly.com/python/'),
('Streamlit documentation','Page navigation, controls, caching and deployment configuration.','https://docs.streamlit.io/')]:
    q=D.add_paragraph()
    link(q,text,url)
    q.add_run('. '+desc)
block('Project outputs','Calculations and figures use the fingerprinted project file, the recorded experiment and the numbered notebooks. Screenshots show the local application. The original researchers supplied the underlying data definitions. The comparisons, interpretation and simulator belong to this portfolio analysis.')

page('Appendix A','Reproduction and verification')
p('Use Python 3.13 and the pinned project requirements in a fresh environment. Start from the project root. The local research path requires the approved CSV. The aggregate application can run without individual booking records.')
table('Execution sequence and checkpoints',['Order','Module or notebook','Expected result'],[
['1','src/audit.py','119,390 rows and 32 fields. Check the source fingerprint before rebuilding.'],
['2','Notebooks 01–03','Define the question, reconcile exclusions and summarize 48,860 development checkouts.'],
['3','Notebooks 04–05','Check seven primary tests and the 48,850-row adjusted fit.'],
['4','Notebook 06','Read the frozen experiment when available. A clean research run fits candidates and scores once.'],
['5','Notebooks 07–08','Reproduce the two scenarios and six proposed management actions.'],
['6','app.py','Verify navigation and compare historical estimates.']], [1.6,4.7,8],'The repository README distinguishes private research replay from aggregate app review. Generated artifacts should be kept together by run.')
block('What was checked','All eight notebooks ran in separate kernels in an isolated copy. The replay verified the saved test predictions instead of tuning or scoring again. Independent checks rebuilt the raw mean tests, Holm corrections, least-squares estimates, covariance matrices and error metrics. The saved model produced the same example values after reload.')
block('Application review','The local review exercised 57 requests, including filter combinations and invalid scenarios. Browser checks covered 1,440 × 960 and 390 × 844 viewports. Separate tests verified the application without row-level data. A local browser simulation cannot establish cloud performance or accessibility certification.')
block('Source identity','The reference SHA-256 fingerprint of hotel_bookings.csv appears in the README and outputs/metrics/audit.json. A different file requires a new audit, a fresh set of results and a revised report.')

page('Appendix B','Evidence and deployment')
table('Where to verify each conclusion',['Question','Project evidence'],[
['Which bookings were excluded?','outputs/tables/cleaning.csv and sensitivity.csv'],
['What differs by month?','outputs/tables/arrival_month.csv and phase3/months.csv'],
['Which contrasts survive adjustment?','outputs/tables/phase3/hac14.csv and robustness.csv'],
['Why choose boosting?','outputs/metrics/phase4/leaderboard.csv and folds.csv'],
['How did later rates compare?','outputs/metrics/phase4/test.json and segments.csv'],
['What should managers verify?','outputs/tables/action_register.csv and Notebook 08']], [6,9],'When a row names a second file, it shares the first file’s folder unless another subfolder is shown. Rate values use source units.')
block('Model checks before release','Load only a trusted copy of the local joblib pipeline. Check its hash against the selection record, use the recorded scikit-learn version and verify the default scenario rates before treating a build as equivalent. The estimator is a historical demonstration.')
block('Deployment boundary','The deployment entry point is deployment/streamlit_app.py. It loads saved summaries and the fitted model. The local application supports combined filters when the private analytical dataset is present. The portable version compares aggregated groups one characteristic at a time. Do not put row-level data or credentials into the public repository.')
block('Future evaluation','Repeat the study on a later period with verified quote-time data. Compare total costs, realized occupancy and error by property and month. Revisit the decision threshold before rolling out a policy. A forecast improvement on its own cannot establish profitability.')
for q,no in zip(toc,[2,4,5,7,9,12,16,20,22,24,25,27,28,29],strict=True):
    field(q,f'PAGEREF Section{no} '+chr(92)+'h',str(no))
target=ROOT/'documentation/Hotel_Room_Pricing_Full_Project_Documentation.docx'
D.save(target)
print(target.name,page_no,'sections',fig_no,'figures',tab_no,'tables')

