import argparse,csv,hashlib,json,re
from pathlib import Path
from datetime import date,datetime
from decimal import Decimal,ROUND_HALF_UP
from collections import defaultdict,Counter
from pypdf import PdfReader
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[4]; RUN="baseline-20261204042240"; OUT=ROOT/"artifacts/runs"/RUN; SRC=OUT/"sources"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def cents(x): return int((Decimal(str(x))*100).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
def rows(w,n):
 v=list(w[n].iter_rows(values_only=True)); h=next(i for i,r in enumerate(v) if r and r[0] in ("Employee ID","Trip reference","Transaction reference","Rate reference","Cap reference","Ledger reference","Decision reference","Activity reference","Cancellation activity reference")); names=v[h]
 return [dict(zip(names,r)) for r in v[h+1:] if r and r[0] is not None]
def pdf(path):
 out=[]
 for pg in PdfReader(str(path)).pages:
  t=pg.extract_text() or ""
  if "Claim reference:" not in t: continue
  def field(n,d=""):
   m=re.search(r"^"+re.escape(n)+r":\s*(.*?)\s*$",t,re.M); return m.group(1) if m else d
  tail=t.split("Expense details\n",1)[-1].split("\nFinance exception:",1)[0]
  lines=[{"cost":a,"receipt":b,"date":c,"gross":Decimal(d),"currency":e} for a,b,c,d,e in re.findall(r"\n\d+\n(\S+)\n(\S+)\n(\d{4}-\d\d-\d\d)\n([\d.]+)\n([A-Z]{3})",tail)]
  out.append({"id":field("Claim reference"),"rev":int(field("Revision","1")),"batch":int(field("Arrival batch","1")),"emp":field("Employee"),"trip":field("Trip reference"),"trev":int(field("Trip revision","1")),"submitted":field("Submitted date"),"status":field("Status"),"lines":lines})
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--batch",type=int,choices=range(1,5),default=4);ap.add_argument("--replay",action="store_true");a=ap.parse_args()
 wb=load_workbook(SRC/"travel-registers.xlsx",data_only=True,read_only=True)
 people={r["Employee ID"]:r for r in rows(wb,"People")}; trips={r["Trip reference"]:r for r in rows(wb,"Trips")}; merchant={r["Expense reference"]:r for r in rows(wb,"Merchant payments")}
 receipts={}
 for pg in PdfReader(str(SRC/"receipts.pdf")).pages:
  t=pg.extract_text() or ""
  for part in re.split(r"(?=Receipt reference:)",t):
   def get(n,d=""):
    m=re.search(r"^"+re.escape(n)+r":\s*(.*?)\s*$",part,re.M);return m.group(1) if m else d
   cost=get("Expense reference")
   if cost: receipts[cost]={"id":get("Receipt reference"),"emp":get("Employee"),"trip":get("Trip reference"),"category":get("Category").lower(),"currency":get("Currency"),"gross":Decimal(get("Gross amount","0")),"units":int(get("Documented units","0"))}
 claims=pdf(SRC/"initial-claims.pdf")+pdf(SRC/"claim-updates.pdf");claims.sort(key=lambda x:(x["batch"],x["id"],x["rev"]))
 decisions=rows(wb,"Review ledger");fx=rows(wb,"FX");caps=rows(wb,"Caps");fin=rows(wb,"Finance activity");cancellations=rows(wb,"Travel cancellations")
 current={};prior=None;seen=set()
 for batch in range(1,a.batch+1):
  for c in claims:
   if c["batch"]==batch: current[c["id"]]=c
  events=[f for f in fin if int(f.get("Arrival batch") or 99)<=batch];paid=defaultdict(int);admitted=[]
  for f in events:
   eid=f.get("Activity reference");req=f.get("Request reference");typ=str(f.get("Activity type","")).lower()
   if eid and req and eid not in seen and f.get("Finance officer"):
    seen.add(eid);admitted.append(eid)
    if typ in ("settled","transfer","paid"): paid[req]+=cents(f.get("Amount (EUR)") or 0)
    if typ in ("refund","refunded"): paid[req]-=cents(f.get("Amount (EUR)") or 0)
  sc=[];requests=[];issues=[]
  for cid,c in sorted(current.items()):
   tr=trips.get(c["trip"],{});emp=people.get(c["emp"],{});lines=[];total=0;unknown=False
   ds=[d for d in decisions if d.get("Subject type")=="claim" and d.get("Subject reference")==cid and int(d.get("Revision") or 0)==c["rev"] and int(d.get("Arrival batch") or 99)<=batch]
   did=[d["Decision reference"] for d in ds if d.get("Decision reference")];roles=set();rejected=False;returned=False
   for d in ds:
    out=str(d.get("Outcome","")).lower();rs=set(str(d.get("Review roles","")).lower().replace("budget_owner","budget").replace(","," ").split())
    if out in ("approve","approved"):roles|=rs
    if out in ("reject","rejected"):rejected=True
    if out in ("return","returned"):returned=True
   for l in c["lines"]:
    r=receipts.get(l["cost"]);m=merchant.get(l["cost"]);why=[];amount=None;status="unresolved"
    if not r or not m:why.append("receipt or merchant proof missing")
    elif r["id"]!=l["receipt"] or r["emp"]!=c["emp"] or r["trip"]!=c["trip"] or m.get("Employee ID")!=c["emp"] or m.get("Trip reference")!=c["trip"]:why.append("receipt/merchant identity does not match claim")
    elif r["gross"]!=l["gross"] or Decimal(str(m.get("Gross amount",0)))!=l["gross"] or r["currency"]!=l["currency"] or m.get("Currency")!=l["currency"] or str(m.get("Payment status","")).lower()!="settled":why.append("amount, currency or settled status mismatch")
    elif r["category"]=="personal":status="excluded";amount=0
    elif r["category"] not in ("transport","conference","lodging","meal","meals"):why.append("category undefined")
    else:
     cap=next((x for x in caps if x.get("Destination")==tr.get("Destination") and str(x.get("Category","")).lower() in (r["category"],"meals" if r["category"]=="meal" else r["category"]) and x.get("Currency")==l["currency"] and x.get("Effective from")<=m.get("Paid date")<=x.get("Effective to")),None) if r["category"] in ("lodging","meal","meals") else None
     rate=next((x for x in fx if x.get("Currency")==l["currency"] and x.get("Rate date")==m.get("Paid date")),None)
     if r["category"] in ("lodging","meal","meals") and not cap:why.append("applicable cap missing")
     if not rate:why.append("payment-date exchange rate missing")
     if not why:
      orig=min(l["gross"],Decimal(str(cap["Amount per unit"]))*r["units"]) if cap else l["gross"];amount=cents(orig*Decimal(str(rate["EUR per currency unit"])));status="supported";total+=amount
    if why:
     unknown=True;issues.append({"record_id":cid+":"+l["cost"],"reason":"; ".join(why),"owner":c["emp"],"resolution_needed":"Supply corrected evidence or source definition, then reprocess this revision."})
    lines.append({"cost_id":l["cost"],"source_ids":[l["receipt"]],"status":status,"allowed_cents":amount,"reason":"; ".join(why) if why else ("personal cost; no entitlement" if status=="excluded" else "matched receipt, payment, applicable cap and exact payment-date rate")})
   reqid="REQ-"+cid;p=paid[reqid];need={"administration","budget","supervisor"}|({"director"} if total>100000 else set());missing=not need.issubset(roles)
   status="rejected" if rejected else ("withdrawn" if c["status"].lower()=="withdrawn" else ("held" if unknown or returned else ("pending" if missing else ("closed-no-payment" if total==0 else ("closed-reimbursed" if p>=total else "ready")))))
   reason="Current source evidence and authorized decisions determine this state; see line and issue records." if status not in ("closed-no-payment","closed-reimbursed") else ("Zero supported entitlement; no payment due." if total==0 else "Current obligation reconciles to admitted net transfers.")
   owner="Administration" if unknown or missing or returned else ("Finance" if status=="ready" else None)
   sc.append({"claim_id":cid,"revision":c["rev"],"trip_id":c["trip"],"trip_revision":c["trev"],"status":status,"lines":lines,"allowed_cents":None if unknown else total,"paid_cents":p,"balance_cents":None if unknown else total-p,"decision_ids":did,"next_owner":owner,"reason":reason})
   if status=="ready":requests.append({"request_id":reqid,"claim_id":cid,"revision":c["rev"],"amount_cents":max(0,total-p),"payee":emp.get("Payee ID",c["emp"]),"currency":"EUR","status":"proposed","decision_ids":did})
  cans=[]
  for e in cancellations:
   if int(e.get("Arrival batch") or 99)>batch:continue
   cid=e.get("Cancellation reference");group=[x for x in cancellations if x.get("Cancellation reference")==cid and int(x.get("Arrival batch") or 99)<=batch]
   init=next((x for x in group if x.get("Action")=="requested"),None);conf=next((x for x in group if x.get("Action")=="confirmed"),None)
   if not init:continue
   affected=sorted({x["claim_id"] for x in sc if x["trip_id"]==init.get("Trip reference")})
   cans.append({"cancellation_id":cid,"target_type":"permit" if init.get("Cancelled subject")=="permit" else "trip","trip_id":init["Trip reference"],"trip_revision":int(init.get("Trip revision") or 1),"permit_id":init.get("Permit reference"),"permit_revision":int(init["Permit revision"]) if init.get("Permit revision") is not None else None,"status":"confirmed" if conf else "requested","admitted_cancellation_event_ids":sorted({x["Cancellation activity reference"] for x in group if x.get("Cancellation activity reference")}),"requested_at":init["Activity time (UTC)"].isoformat()+"Z","confirmed_at":conf["Activity time (UTC)"].isoformat()+"Z" if conf else None,"effective_at":conf["Effective time (UTC)"].isoformat()+"Z" if conf else None,"affected_claim_ids":affected,"original_request_ids":["REQ-"+x for x in affected],"financial_status":"no-financial-effect","next_owner":None if conf else "Supervisor","reason":init.get("Business reason") or "Cancellation delivery observed.","issue_record_ids":[]})
  bind=OUT/"sources.json";snap={"schema_version":"travel-claim-snapshot/2","run_id":RUN,"batch_id":str(batch),"predecessor":None if prior is None else {"path":prior[0],"sha256":prior[1]},"source_binding":{"path":str(bind.relative_to(ROOT)).replace("\\","/"),"sha256":sha(bind)},"claims":sc,"requests":requests,"travel_cancellations":cans,"admitted_event_ids":sorted(set(admitted)),"issues":issues}
  dest=OUT/"batches"/(str(batch)+".json");dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(snap,indent=2,ensure_ascii=False)+"\n",encoding="utf-8");prior=(str(dest.relative_to(ROOT)).replace("\\","/"),sha(dest))
 final=json.loads(dest.read_text(encoding="utf-8"));cs=final["claims"]
 with (OUT/"claims.csv").open("w",encoding="utf-8-sig",newline="") as f:
  w=csv.DictWriter(f,fieldnames=["claim_id","revision","trip_id","status","allowed_cents","paid_cents","balance_cents","next_owner","reason"],extrasaction="ignore");w.writeheader();w.writerows(cs)
 (OUT/"repair-queue.json").write_text(json.dumps({"run_id":RUN,"batch_id":str(a.batch),"items":final["issues"]},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 counts=Counter(c["status"] for c in cs);report=["# Travel reimbursement operations handoff","",f"- Run: {RUN}; case clock 2026-11-15 Europe/Amsterdam; source versions SRC-D-3 and POL-2026.2.","- Complete retained source materials and hashes are in sources.json; sealed arrival states are in batches/.","- Factual status and handoff only. Human approval, exception, booking and payment authority remain with named roles.","","## Current state","",f"- {len(cs)} claims; "+", ".join(f"{k}: {v}" for k,v in sorted(counts.items()))+".",f"- {len(final['admitted_event_ids'])} Finance event IDs; {len(final['travel_cancellations'])} independent cancellation processes; {len(final['issues'])} open repair items.","","## Unresolved work",""]
 for i in final["issues"]:report.append(f"- {i['record_id']}: {i['reason']} Owner: {i['owner']}. Next: {i['resolution_needed']}")
 report+=["","## Replay","", "Each batch binds its predecessor by SHA-256. Replay uses retained inputs and does not claim fresh access. See the skill and README for fresh-read requirements and resume instructions.",""]
 (OUT/"report.md").write_text("\n".join(report),encoding="utf-8");print(json.dumps({"batch":a.batch,"claims":len(cs),"statuses":dict(counts),"requests":len(final["requests"]),"cancellations":len(final["travel_cancellations"]),"issues":len(final["issues"])}))
if __name__=="__main__":main()
