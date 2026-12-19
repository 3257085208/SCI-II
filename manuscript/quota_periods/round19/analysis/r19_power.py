#!/usr/bin/env python3
"""Task A3: Round18 paired-block variance, sensitivity and power diagnostics (offline)."""
import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
from statistics import NormalDist
ND=NormalDist()
def boot_ci(x,seed=19100,B=20000):
    x=np.asarray(x); rng=np.random.default_rng(seed); bs=np.exp(np.log(x)[rng.integers(0,len(x),size=(B,len(x)))].mean(axis=1)); return float(np.exp(np.mean(np.log(x)))),float(np.quantile(bs,.025)),float(np.quantile(bs,.975))
def ols(y,x):
    x=np.asarray(x,float); y=np.asarray(y,float); X=np.column_stack([np.ones(len(x)),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]; res=y-X@b; n,p=X.shape; s2=res@res/(n-p); cov=s2*np.linalg.inv(X.T@X); return b,np.sqrt(np.diag(cov)),res
def power_analytic(sigma,theta,margin=1.05,alpha=.05,power=.8):
    d=math.log(margin); gap=d-math.log(theta); return math.ceil(((ND.inv_cdf(1-alpha)+ND.inv_cdf(power))*sigma/gap)**2)
def power_sim(sigma,theta,n,margin=1.05,alpha=.05,seed=19102,nsim=50000):
    rng=np.random.default_rng(seed); d=math.log(margin); z=ND.inv_cdf(1-alpha)
    mbar=rng.normal(math.log(theta),sigma/math.sqrt(n),size=nsim)
    s=sigma*np.sqrt(rng.chisquare(n-1,size=nsim)/(n-1))
    return float(np.mean(mbar+z*s/math.sqrt(n)<d))
def min_n_sim(sigma,theta,target,margin=1.05,alpha=.05,seed=19102,nsim=50000):
    lo=2; hi=20000
    if power_sim(sigma,theta,hi,margin,alpha,seed,nsim)<target: return (None,None)
    while lo<hi:
        mid=(lo+hi)//2
        if power_sim(sigma,theta,mid,margin,alpha,seed,nsim)>=target: hi=mid
        else: lo=mid+1
    return lo,power_sim(sigma,theta,lo,margin,alpha,seed,nsim)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--r18",type=Path,required=True); ap.add_argument("--out",type=Path,required=True); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    var_rows=[]; order_rows=[]; loo_rows=[]; power_rows=[]; outliers=[]
    sigmas={}
    for node in ("LEC-069","LEC-058"):
        c=pd.read_csv(a.r18/"data"/node/"arm_block_metrics.csv"); arms=["H5","H100","Original","Sparse","busy_only"]
        for met in ("G4_p99","Gc_closed_p99","Gc_closed_rate"):
            p=c.pivot(index="block",columns="arm",values=met)[arms]
            for arm in arms:
                y=np.log(p[arm].values); var_rows.append({"node":node,"metric":met,"arm":arm,"n_blocks":len(y),"geo_mean":float(np.exp(y.mean())),"sd_log":float(y.std(ddof=1)),"geo_cv_pct":float((math.exp(y.std(ddof=1))-1)*100),"min":float(p[arm].min()),"max":float(p[arm].max())})
            # two-way additive variance components on log scale
            Y=np.log(p.values); gm=Y.mean(); bm=Y.mean(axis=1)-gm; am=Y.mean(axis=0)-gm; resid=Y-gm-bm[:,None]-am[None,:]
            var_rows.append({"node":node,"metric":met,"arm":"ALL_two_way","n_blocks":len(p),"sd_log":float(Y.std(ddof=1)),"var_between_blocks":float(bm.var(ddof=1)),"var_residual_within_block":float((resid**2).sum()/((Y.shape[0]-1)*(Y.shape[1]-1))),"icc_block":float(bm.var(ddof=1)/(bm.var(ddof=1)+(resid**2).sum()/((Y.shape[0]-1)*(Y.shape[1]-1))))})
        # paired ratios and variance
        for name,num,den,met in [("primary_busy_Original","busy_only","Original","G4_p99"),("closed_busy_H5","busy_only","H5","Gc_closed_p99"),("closed_rate_busy_H5","busy_only","H5","Gc_closed_rate"),("closed_Original_H5","Original","H5","Gc_closed_p99"),("closed_Sparse_H5","Sparse","H5","Gc_closed_p99")]:
            p=c.pivot(index="block",columns="arm",values=met); r=(p[num]/p[den]).values; lr=np.log(r); est,lo,hi=boot_ci(r)
            # leave one block out
            loo=[float(np.exp(np.delete(lr,i).mean())) for i in range(len(lr))]; j=int(np.argmax(np.abs(lr-lr.mean())))
            var_rows.append({"node":node,"metric":met,"arm":"RATIO_"+name,"n_blocks":len(r),"geo_mean_ratio":est,"ci95_lo":lo,"ci95_hi":hi,"sd_log_ratio":float(lr.std(ddof=1)),"se_log_ratio":float(lr.std(ddof=1)/math.sqrt(len(lr))),"median_ratio":float(np.median(r)),"min_ratio":float(r.min()),"max_ratio":float(r.max()),"max_abs_log_resid_block":int(c.block.values[j]),"loo_min":min(loo),"loo_max":max(loo),"loo_range":max(loo)-min(loo)})
            if name in ("primary_busy_Original","closed_busy_H5"):
                sigmas[(node,name)]=float(lr.std(ddof=1))
                # outlier influence: leave-one-out change vs full estimate
                for i in range(len(lr)): loo_rows.append({"node":node,"contrast":name,"metric":met,"omitted_block":i,"full_ratio":float(np.exp(lr.mean())),"loo_ratio":float(np.exp(np.delete(lr,i).mean())),"log_change":float(np.exp(np.delete(lr,i).mean())-np.exp(lr.mean()))})
                # outliers via studentized residual on log ratio
                sd=lr.std(ddof=1); z=(lr-lr.mean())/sd
                for i,zz in enumerate(z):
                    if abs(zz)>2: outliers.append({"node":node,"contrast":name,"block":int(c.block.values[i]),"log_ratio":float(lr[i]),"ratio":float(r[i]),"studentized_deviation":float(zz)})
        # order and time trend on G4 and Gc log per arm
        for met in ("G4_p99","Gc_closed_p99"):
            for arm in arms:
                g=c[c.arm==arm].sort_values("block"); y=np.log(g[met].values); blk=g.block.values.astype(float); ordi=g.order.values.astype(float); dirf=(g.direction.astype(str)=="forward").values.astype(float)
                b,se,res=ols(y,blk); order_rows.append({"node":node,"metric":met,"arm":arm,"term":"block_index","slope_log_per_block":float(b[1]),"se":float(se[1]),"ci95_lo":float(b[1]-1.96*se[1]),"ci95_hi":float(b[1]+1.96*se[1]),"pct_per_10blocks":float((np.exp(b[1]*10)-1)*100)})
                b,se,res=ols(y,ordi); order_rows.append({"node":node,"metric":met,"arm":arm,"term":"order_within_block","slope_log_per_order":float(b[1]),"se":float(se[1]),"ci95_lo":float(b[1]-1.96*se[1]),"ci95_hi":float(b[1]+1.96*se[1]),"pct_per_order":float((np.exp(b[1])-1)*100)})
                # direction effect (forward vs reverse) difference of means, naive se for display
                mf=y[dirf==1].mean(); mr=y[dirf==0].mean(); order_rows.append({"node":node,"metric":met,"arm":arm,"term":"forward_vs_reverse_logdiff","estimate":float(mf-mr),"se":float(math.sqrt(y[dirf==1].var(ddof=1)/sum(dirf==1)+y[dirf==0].var(ddof=1)/sum(dirf==0)),),"ratio":float(np.exp(mf-mr))})
                # order-by-direction interaction via OLS with interaction
                X=np.column_stack([np.ones(len(y)),ordi,dirf,ordi*dirf]); bb=np.linalg.lstsq(X,y,rcond=None)[0]; order_rows.append({"node":node,"metric":met,"arm":arm,"term":"order_x_forward_interaction","estimate":float(bb[3])})
    # power table using sigma(s) from R18 closed busy/H5; also primary sigma; both-host joint
    sigma_closed={"LEC-069":sigmas[("LEC-069","closed_busy_H5")],"LEC-058":sigmas[("LEC-058","closed_busy_H5")]}; sigma_mean=math.sqrt(np.mean([v*v for v in sigma_closed.values()])); sigma_primary=float(np.mean([sigmas[(n,"primary_busy_Original")] for n in ("LEC-069","LEC-058")]))
    for sig_label,sig in [("closed_busy_H5_LEC-069",sigma_closed["LEC-069"]),("closed_busy_H5_LEC-058",sigma_closed["LEC-058"]),("closed_busy_H5_pooled_rms",sigma_mean),("primary_busy_Original_mean",sigma_primary)]:
        for theta in (1.00,1.01,1.02,1.03,1.04):
            for pwr in (0.80,0.90):
                na=power_analytic(sig,theta,power=pwr); ns,ps=min_n_sim(sig,theta,pwr,seed=19102,nsim=50000)
                # both-host joint analytic per-host power needed; sigma hosts differ use normal approx via sum? approximate equal sigma_mean; also simulate two hosts jointly both pass
                p_each=pwr**0.5; na_joint=power_analytic(sigma_mean,theta,power=p_each)
                # simulate both-host using sufficient stats with their sigmas at n=na_joint
                rng=np.random.default_rng(19103+int(theta*1000)+int(pwr*100)); d=math.log(1.05); z=ND.inv_cdf(.95); nsim=50000; n=na_joint; oks=np.ones(nsim,dtype=bool)
                for nt,sg in zip(("LEC-069","LEC-058"),(sigma_closed["LEC-069"],sigma_closed["LEC-058"])):
                    mb=rng.normal(math.log(theta),sg/math.sqrt(n),size=nsim); ss=sg*np.sqrt(rng.chisquare(n-1,size=nsim)/(n-1)); ok=(mb+z*ss/math.sqrt(n)<d); oks&=ok
                pj=float(oks.mean())
                power_rows.append({"sigma_case":sig_label,"sigma_log":sig,"true_ratio":theta,"target_power":pwr,"margin_ratio":1.05,"alpha_one_sided":.05,"n_analytic_per_host":na,"n_sim_per_host":ns,"sim_power_at_n_sim":ps,"n_both_hosts_analytic_equal_sigma":na_joint,"sim_joint_pass_prob_at_n_joint":pj,"simulations":50000})
    pd.DataFrame(var_rows).to_csv(a.out/"round18_variance_summary.csv",index=False); pd.DataFrame(order_rows).to_csv(a.out/"round18_order_trend.csv",index=False); pd.DataFrame(loo_rows).to_csv(a.out/"round18_leave_one_out.csv",index=False); pd.DataFrame(power_rows).to_csv(a.out/"round18_power_sample_sizes.csv",index=False); pd.DataFrame(outliers).to_csv(a.out/"round18_outlier_influence.csv",index=False)
    summary={"sigmas_log":{f"{k[0]}_{k[1]}":v for k,v in sigmas.items()},"sigma_closed_mean":sigma_mean,"sigma_primary_mean":sigma_primary,"margin_ratio":1.05,"margin_log":math.log(1.05),"alpha_one_sided":.05,"bootstrap_seed":19100,"simulation_seed_base":19102,"notes":"Analytic uses z normal approximation; simulation uses sample SD t-like rejection; joint uses independent hosts with their R18 sigmas and equal-sigma analytic n. Power is per-host unless labelled joint; no margin change."}
    (a.out/"round18_power_summary.json").write_text(json.dumps(summary,indent=2)+"\n"); print(json.dumps(summary,indent=2)); print("power rows",len(power_rows))
if __name__=="__main__": main()