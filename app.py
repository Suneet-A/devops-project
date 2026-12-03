import os, sqlite3, csv, io
from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Flask, render_template, request, redirect, url_for, flash, Response
app=Flask(__name__)
app.secret_key=os.getenv('SECRET_KEY','local-demo-only')
MYSQL=os.getenv('DB_HOST')
def db():
    if MYSQL:
        import pymysql
        return pymysql.connect(host=MYSQL,user=os.getenv('DB_USER','fintrack'),password=os.getenv('DB_PASSWORD','fintrack'),database=os.getenv('DB_NAME','fintrack'),cursorclass=pymysql.cursors.DictCursor)
    c=sqlite3.connect(os.getenv('SQLITE_PATH','fintrack.db')); c.row_factory=sqlite3.Row; return c
def query(sql,args=(),fetch=False):
    c=db()
    try:
        cur=c.cursor(); cur.execute(sql.replace('?', '%s') if MYSQL else sql,args)
        if fetch: return [dict(r) for r in cur.fetchall()]
        c.commit()
    finally: c.close()
def init():
    ident='INT AUTO_INCREMENT PRIMARY KEY' if MYSQL else 'INTEGER PRIMARY KEY AUTOINCREMENT'
    query(f'CREATE TABLE IF NOT EXISTS transactions (id {ident}, title VARCHAR(120) NOT NULL, kind VARCHAR(10) NOT NULL, category VARCHAR(50) NOT NULL, amount DECIMAL(12,2) NOT NULL, day DATE NOT NULL)')
def money(value):
    return Decimal(str(value)).quantize(Decimal('0.01'))

def selected_rows():
    month=request.args.get('month',date.today().strftime('%Y-%m'))
    if month!='all':
        try: date.fromisoformat(month+'-01')
        except ValueError: month=date.today().strftime('%Y-%m')
    rows=query('SELECT * FROM transactions ORDER BY day DESC,id DESC',fetch=True)
    for r in rows: r['amount']=money(r['amount']); r['day']=str(r['day'])
    return month,[r for r in rows if month=='all' or r['day'].startswith(month)]

@app.route('/')
def index():
    month,rows=selected_rows()
    income=sum((r['amount'] for r in rows if r['kind']=='Income'),Decimal(0))
    expense=sum((r['amount'] for r in rows if r['kind']=='Expense'),Decimal(0))
    categories={}
    for r in rows:
        if r['kind']=='Expense': categories[r['category']]=categories.get(r['category'],Decimal(0))+r['amount']
    budgets=query('SELECT * FROM budgets WHERE month=?',(month,),True) if month!='all' else []
    for b in budgets: b['spent']=categories.get(b['category'],Decimal(0)); b['remaining']=money(b['amount'])-b['spent']
    goals=query('SELECT * FROM goals ORDER BY id DESC',fetch=True)
    return render_template('index.html',rows=rows,income=income,expense=expense,today=date.today().isoformat(),month=month,categories=sorted(categories.items(),key=lambda x:-x[1]),budgets=budgets,goals=goals,rate=(income-expense)*100/income if income else None)

@app.post('/budget')
def budget():
    try:
        month=request.form['month']; date.fromisoformat(month+'-01'); category=request.form['category'].strip(); amount=valid_amount(request.form['amount'])
        if not category or len(category)>50: raise ValueError()
        sql='INSERT INTO budgets(month,category,amount) VALUES(?,?,?) '
        sql+= 'ON DUPLICATE KEY UPDATE amount=VALUES(amount)' if MYSQL else 'ON CONFLICT(month,category) DO UPDATE SET amount=excluded.amount'
        query(sql,(month,category,str(amount)))
    except (ValueError,InvalidOperation,KeyError): flash('Invalid budget details.')
    return redirect(url_for('index',month=request.form.get('month','all')))

def valid_amount(raw,zero=False):
    n=Decimal(raw)
    if not n.is_finite() or n<0 or (not zero and n==0) or n>9999999999 or n.as_tuple().exponent < -2: raise ValueError()
    return n

@app.post('/goal')
def goal():
    try:
        title=request.form['title'].strip(); target=valid_amount(request.form['target']); saved=valid_amount(request.form['saved'],True)
        if not title or len(title)>120 or saved>target: raise ValueError()
        query('INSERT INTO goals(title,target,saved) VALUES(?,?,?)',(title,str(target),str(saved)))
    except (ValueError,InvalidOperation,KeyError): flash('Invalid goal details.')
    return redirect(url_for('index'))

@app.post('/goal/<int:ident>')
def update_goal(ident):
    try:
        saved=valid_amount(request.form['saved'],True)
        query('UPDATE goals SET saved=? WHERE id=? AND target>=?',(str(saved),ident,str(saved)))
    except (ValueError,InvalidOperation,KeyError): flash('Invalid savings amount.')
    return redirect(url_for('index'))

@app.get('/export')
def export():
    month,rows=selected_rows(); out=io.StringIO(); writer=csv.writer(out); writer.writerow(['Date','Title','Type','Category','Amount'])
    def safe(v): return "'"+v if v.lstrip().startswith(('=','+','-','@')) else v
    for r in rows: writer.writerow([r['day'],safe(r['title']),r['kind'],safe(r['category']),r['amount']])
    return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=fintrack.csv'})

@app.post('/save')
def save():
    try:
        title=request.form['title'].strip(); kind=request.form['kind']; category=request.form['category'].strip(); amount=Decimal(request.form['amount']); day=date.fromisoformat(request.form['day']).isoformat(); ident=request.form.get('id','')
        if not title or len(title)>120 or not category or len(category)>50 or kind not in ('Income','Expense') or not amount.is_finite() or not 0<amount<=9999999999 or amount.as_tuple().exponent < -2: raise ValueError()
        args=(title,kind,category,str(amount),day)
        if ident: query('UPDATE transactions SET title=?,kind=?,category=?,amount=?,day=? WHERE id=?',args+(int(ident),))
        else: query('INSERT INTO transactions(title,kind,category,amount,day) VALUES(?,?,?,?,?)',args)
        flash('Transaction saved.')
    except (ValueError,InvalidOperation,KeyError): flash('Please enter valid transaction details.')
    return redirect(url_for('index'))
@app.post('/delete/<int:ident>')
def delete(ident):
    query('DELETE FROM transactions WHERE id=?',(ident,)); return redirect(url_for('index'))
@app.get('/health')
def health():
    query('SELECT 1',fetch=True); return {'status':'ok'}
init()
query('CREATE TABLE IF NOT EXISTS budgets (month VARCHAR(7) NOT NULL, category VARCHAR(50) NOT NULL, amount DECIMAL(12,2) NOT NULL, PRIMARY KEY(month,category))')
query('CREATE TABLE IF NOT EXISTS goals (id '+('INT AUTO_INCREMENT PRIMARY KEY' if MYSQL else 'INTEGER PRIMARY KEY AUTOINCREMENT')+', title VARCHAR(120) NOT NULL, target DECIMAL(12,2) NOT NULL, saved DECIMAL(12,2) NOT NULL)')
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',5000)))
