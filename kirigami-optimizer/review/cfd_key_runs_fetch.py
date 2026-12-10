import os, sys, json, csv, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0,"/home/user/kiragami_workflow/kirigami-optimizer")
import urllib3
from simscale_sdk import ApiClient, Configuration, SimulationRunsApi
from simscale.results import maybe_unzip, parse_force_coefficients
S=os.environ["S"]
c=Configuration(); c.host="https://api.simscale.com/v0"; c.ssl_ca_cert="/root/.ccr/ca-bundle.crt"; c.api_key={"X-API-KEY":os.environ["SIMSCALE_API_KEY"]}
api=ApiClient(c); pid=os.environ["SIMSCALE_PROJECT_ID"]; R=SimulationRunsApi(api)
http=urllib3.PoolManager(ca_certs="/root/.ccr/ca-bundle.crt")
def get(u): return http.request("GET",u,headers={"X-API-KEY":os.environ["SIMSCALE_API_KEY"]}).data
ref={x["design_id"]:x for x in csv.DictReader(open("exports/all_runs.csv"))}
want=["design_0057","design_0049","design_0065","design_0023","design_0044","design_0005","design_0055","design_0062","design_0043"]
runs=json.load(open(S+"/runs.json")); out={}
for name in want:
    for n,sid,rid,_,st,cpu in runs:
        if n!=name or st!="FINISHED": continue
        res={x.category:x for x in (R.get_simulation_run_results(pid,sid,rid,page=1,limit=100).embedded or [])}
        fc=maybe_unzip(get(res["FORCE_COEFFICIENTS_PLOT"].download.url))
        cd=parse_force_coefficients(fc,0.1)["cd"]
        tag=f"{name}_{rid[:6]}"
        open(f"{S}/cfd/{tag}_force.csv","w").write(fc)
        open(f"{S}/cfd/{tag}_resid.csv","w").write(maybe_unzip(get(res["RESIDUALS_PLOT"].download.url)))
        wb=res["SOLUTION"].workbench_url
        out.setdefault(name,[]).append(dict(tag=tag,sid=sid,rid=rid,cd=cd,cpu=cpu,workbench=wb,ledger_cd=ref.get(name,{}).get("Cd")))
        print(name,rid[:6],"Cd %.4f"%cd,"ledger",ref.get(name,{}).get("Cd"),"cpu",cpu)
json.dump(out,open(S+"/cfd/index.json","w"),indent=1)
