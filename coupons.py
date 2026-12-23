"""Conservative coupon discovery: public advertisements are never checkout confirmation."""
import re,time
from decimal import Decimal, ROUND_HALF_UP
from market import Page

def discover(html, url):
    page=Page(); page.feed(html)
    text=' '.join(' '.join(page.text).split())
    rows=[]
    for match in re.finditer(r'\b(?:coupon|promo|discount|gutschein|rabatt)\s*(?:code)?\s*[:：]\s*([A-Z0-9][A-Z0-9_-]{2,30})\b',text,re.I):
        code=match[1].upper()
        if code in {'CODE','OFF','SAVE','NONE','ENTER','YOUR','APPLY'}:continue
        context=text[max(0,match.start()-100):match.end()+100]
        amounts=re.findall(r'(?<![\d.])(\d{1,2}(?:\.\d+)?)\s*%',context)
        percent=float(amounts[0]) if len(amounts)==1 and 0<float(amounts[0])<100 else None
        if not any(r['code']==code for r in rows):rows.append(dict(code=code,percent=percent,source=url,context=context,checked=int(time.time()*1000),status='ungeprüft'))
    return rows[:50]

def estimate(price,percent):
    p=Decimal(str(price)); r=Decimal(str(percent))
    if not p.is_finite() or not r.is_finite() or p<0 or not 0<r<100:raise ValueError('Rabatt ungültig')
    return float((p*(1-r/100)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
