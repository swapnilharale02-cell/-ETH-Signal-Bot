import os, requests, pandas as pd
BASE='https://fapi.binance.com'; S='ETHUSDT'; TOKEN=os.getenv('TELEGRAM_BOT_TOKEN',''); CHAT=os.getenv('TELEGRAM_CHAT_ID','')
def api(path,p=None):
 r=requests.get(BASE+path,params=p,timeout=20,headers={'User-Agent':'signalbot'}); r.raise_for_status(); return r.json()
def candles(tf):
 a=api('/fapi/v1/klines',{'symbol':S,'interval':tf,'limit':250}); d=pd.DataFrame(a,columns=['t','o','h','l','c','v','ct','qv','n','tb','tq','x'])
 for k in ['o','h','l','c','v']: d[k]=d[k].astype(float)
 d.t=pd.to_datetime(d.t,unit='ms',utc=True)
 for n in [9,21,50,200]: d[f'e{n}']=d.c.ewm(span=n,adjust=False).mean()
 delta=d.c.diff(); g=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); l=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean(); d['rsi']=100-100/(1+g/l.replace(0,float('nan')))
 tr=pd.concat([d.h-d.l,(d.h-d.c.shift()).abs(),(d.l-d.c.shift()).abs()],axis=1).max(axis=1); d['atr']=tr.ewm(alpha=1/14,adjust=False).mean(); d['vma']=d.v.rolling(20).mean()
 return d.iloc[-2]
def trend(tf):
 x=candles(tf)
 return ('UP' if x.e9>x.e21>x.e50 and x.c>x.e200 else 'DOWN' if x.e9<x.e21<x.e50 and x.c<x.e200 else 'MIXED'),x
def run():
 t15,x=trend('15m'); t1,_=trend('1h'); t4,_=trend('4h'); funding=float(api('/fapi/v1/premiumIndex',{'symbol':S})['lastFundingRate']); oi=float(api('/fapi/v1/openInterest',{'symbol':S})['openInterest']); ls=api('/futures/data/globalLongShortAccountRatio',{'symbol':S,'period':'15m','limit':1})[-1]; lr=float(ls['longAccount']); sr=float(ls['shortAccount']); vol=bool(pd.notna(x.vma) and x.v>1.15*x.vma)
 long=t15=='UP' and t1=='UP' and t4 in ['UP','MIXED'] and 50<=x.rsi<=70 and vol and x.c>x.o; short=t15=='DOWN' and t1=='DOWN' and t4 in ['DOWN','MIXED'] and 30<=x.rsi<=50 and vol and x.c<x.o; sig='LONG' if long else 'SHORT' if short else 'WAIT'; p=float(x.c); a=float(x.atr)
 sl=p-1.5*a if sig=='LONG' else p+1.5*a if sig=='SHORT' else None; tps=[p+a,p+2*a,p+3*a] if sig=='LONG' else [p-a,p-2*a,p-3*a] if sig=='SHORT' else [None]*3
 f=lambda v:'—' if v is None else f'${v:,.2f}'
 msg=f"{'🟢' if sig=='LONG' else '🔴' if sig=='SHORT' else '🟡'} ETHUSDT {sig}\nClosed candle: {x.t}\nReference: ${p:,.2f}\nSL {f(sl)} | TP1 {f(tps[0])} | TP2 {f(tps[1])} | TP3 {f(tps[2])}\nRSI: {x.rsi:.1f} | Volume confirm: {vol}\nTrends: 15m {t15} / 1h {t1} / 4h {t4}\nFunding: {funding*100:.4f}% per funding interval\nOI: {oi:,.0f} ETH\nLong accounts: {lr*100:.1f}% | Short: {sr*100:.1f}%\nExperimental signal only; verify manually. No orders placed."
 print(msg)
 if TOKEN and CHAT: requests.post(f'https://api.telegram.org/bot{TOKEN}/sendMessage',json={'chat_id':CHAT,'text':msg},timeout=20).raise_for_status()
if __name__=='__main__': run()
