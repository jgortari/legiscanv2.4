import io, hashlib, json
import pandas as pd
from pypdf import PdfReader


def calculate(rows):
    df=pd.DataFrame(rows).copy()
    for col in ['Revenue change','Personnel cost','Operating cost','Capital cost','Other cost']:
        df[col]=pd.to_numeric(df[col],errors='raise')
    df['Net fiscal impact']=df['Revenue change']-df[['Personnel cost','Operating cost','Capital cost','Other cost']].sum(axis=1)
    return df


def fiscal_tab(st,bills,year,detail,saved_ai,context,summary,secret,render_report):
    st.header('Fiscal note intelligence')
    st.caption('Preliminary staff research only. Not an official fiscal note or legal opinion.')
    if not bills:
        st.info('Load a legislative inventory first.');return
    bill=st.selectbox('Bill for fiscal analysis',bills,format_func=lambda b:f"{b['number']} — {b['title']}",key='fiscal_bill')
    st.markdown('[Official Nevada legislative information (NELIS)](https://www.leg.state.nv.us/App/NELIS/REL/)')
    if bill.get('url'):st.write('LegiScan source: '+bill['url'])
    st.caption('Official fiscal notes are not automatically retrieved. Download them from the official legislative bill page and upload below. Only upload documents authorized for external AI processing.')
    uploads=st.file_uploader('Fiscal notes (PDF or TXT)',type=['pdf','txt'],accept_multiple_files=True,key='fiscal_upload')
    assumptions=st.text_area('Local assumptions and context',placeholder='Affected funds, staffing, existing expenditures, implementation scenarios…',key='fiscal_assumptions')
    signature=hashlib.sha256(json.dumps([str(bill['bill_id']),bill.get('change_hash'),context,assumptions,[(f.name,hashlib.sha256(f.getvalue()).hexdigest()) for f in uploads]]).encode()).hexdigest()
    if st.button('Analyze fiscal impacts',disabled=not secret('OPENAI_API_KEY') or not secret('LEGISCAN_API_KEY')):
        try:
            with st.spinner('Retrieving bill text and analyzing fiscal evidence…'):
                _,text,doc,stale=detail(bill)
                if not text.strip():raise ValueError('No extractable bill text.')
                notes=[]
                for f in uploads:
                    if len(f.getvalue())>20_000_000:raise ValueError('Uploaded document exceeds 20 MB.')
                    pages=[p.extract_text() or '' for p in PdfReader(io.BytesIO(f.getvalue())).pages] if f.name.lower().endswith('.pdf') else [f.getvalue().decode('utf-8-sig')]
                    if not any(p.strip() for p in pages):raise ValueError('An uploaded note has no extractable text; OCR is not supported.')
                    notes.append({'filename':f.name,'pages':[{'page':i+1,'text':p} for i,p in enumerate(pages)]})
                payload={'bill':summary(bill),'document':doc,'bill_text':text,'uploaded_notes':notes,'local_assumptions':assumptions}
                if len(json.dumps(payload))>180000:raise ValueError('Combined documents exceed analysis limit; use fewer notes or shorter documents.')
                result=saved_ai(context+' Produce fiscal note research as JSON with executive_summary, applicability, revenue_impacts, expenditure_impacts, mandates_and_discretion, fiscal_note_comparison, required_data, departmental_review, effective_dates, preliminary_narrative, evidence, uncertainties. Separate City General Fund, other City funds, regional entities and state impacts. Separate recurring and one-time costs. Identify each uploaded note by filename, submitting entity, bill version, page and fiscal year when supported. Preserve conflicting estimates; never add overlapping estimates. Distinguish source-reported amounts from user assumptions; no invented dollar amounts. If no notes supplied say official notes not reviewed. Do not treat missing costs as zero. Cite bill sections and note pages; distinguish inference from explicit requirements.',payload)
                st.session_state.fiscal_result=(signature,doc,stale,result)
        except ValueError as e:st.error(str(e) if str(e).startswith(('No extractable','An uploaded','Combined documents','Uploaded document')) else 'Document or response format error.')
        except Exception as e:st.error('Fiscal analysis failed: '+type(e).__name__)
    saved=st.session_state.get('fiscal_result')
    if saved and saved[0]==signature:
        _,doc,stale,result=saved
        st.caption(doc+(' • Cached fallback' if stale else ''));render_report(result)
        from docx import Document
        d=Document();d.add_heading(f"{bill['number']} — Preliminary fiscal analysis",0);d.add_paragraph(doc+' | LegiScan CC BY 4.0 | AI-generated, staff review required')
        d.add_paragraph(bill.get('url') or '');d.add_paragraph('Uploaded notes: '+(', '.join(f.name for f in uploads) or 'None'))
        def write(v):
            if isinstance(v,dict):
                for k,x in v.items():d.add_paragraph(k.replace('_',' ').title(),style='Heading 2');write(x)
            elif isinstance(v,list):
                for x in v:write(x)
            else:d.add_paragraph(str(v))
        write(result);buf=io.BytesIO();d.save(buf)
        st.download_button('Download fiscal analysis (Word)',buf.getvalue(),f"{bill['number']}-fiscal-analysis.docx")
    st.subheader('Multiyear fiscal estimate')
    st.caption('Manual scenario, separate from AI analysis. Enter signed revenue changes and positive costs (negative for savings). Zeros are placeholders, not findings. Net positive means improved fiscal position.')
    start=st.number_input('First fiscal year ending',min_value=2000,max_value=2100,value=2028,step=1,key='fiscal_start')
    cols=['Revenue change','Personnel cost','Operating cost','Capital cost','Other cost']
    initial=pd.DataFrame([{'Fiscal year':int(start)+i,**dict.fromkeys(cols,0.0)} for i in range(5)])
    rows=st.data_editor(initial,hide_index=True,disabled=['Fiscal year'],key=f'fiscal_model_{bill["bill_id"]}_{start}')
    df=calculate(rows)
    st.metric('Five-year net fiscal impact',f"${df['Net fiscal impact'].sum():,.0f}")
    st.dataframe(df,hide_index=True)
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine='openpyxl') as writer:
        df.to_excel(writer,index=False,sheet_name='Scenario')
        ws=writer.sheets['Scenario']
        for r in range(2,len(df)+2):
            ws.cell(r,7,f'=B{r}-SUM(C{r}:F{r})')
            for c in range(2,8):ws.cell(r,c).number_format='"$"#,##0.00;[Red]("$"#,##0.00)'
        ws.freeze_panes='B2'
        for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=22
        pd.DataFrame({'Notes':[f"Bill {bill['number']} — {year}",'User-entered scenario; not official fiscal estimate','Zero values are placeholders',assumptions,'Legislative data: LegiScan CC BY 4.0']}).to_excel(writer,index=False,sheet_name='Assumptions')
    st.download_button('Download fiscal scenario (Excel)',buf.getvalue(),f"{bill['number']}-scenario.xlsx")
