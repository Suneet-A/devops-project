import os, sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Flask, render_template, request, redirect, url_for, flash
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
@app.route('/')
def index():
    rows=query('SELECT * FROM transactions ORDER BY day DESC,id DESC',fetch=True)
    for r in rows: r['amount']=float(r['amount']); r['day']=str(r['day'])
    income=sum(r['amount'] for r in rows if r['kind']=='Income'); expense=sum(r['amount'] for r in rows if r['kind']=='Expense')
    return render_template('index.html',rows=rows,income=income,expense=expense,today=date.today().isoformat())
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
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',5000)))
