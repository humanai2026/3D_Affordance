# -*- coding: utf-8 -*-
# subconscious_atoms.py v1.8.1 (SWM-7 REM-7 Step-2: Bumpless Return & Yawed-Foot Chained Shift)
import math
from subconscious_core import ReadOnlySubconsciousBlock,Servo_PlumbedSpineAndNeck,Servo_UnipedalSphericalPillar,clamp,closed_chain_stance_hip_rz_target,cos_ramp,fuse_unipedal_pillar_and_spine,init_closed_chain_ego_heading,level_ankle_targets,min_jerk,open_chain_leg_gravity_ff,read_unipedal_ego_frame,update_ego_velocities
from subconscious_rock_atoms import compute_2d_diagonal_bipedal_suspension_cmd,evaluate_2d_diagonal_bridge_status,init_2d_diagonal_suspension_state
from subconscious_step_atoms import Atom_Bipedal2DWeightRock,Atom_StepCloseToLighthouse,summarize_rock_audit,summarize_step_close_audit
from subconscious_distal_atoms import Atom_UnipedalBarefootTactileBrush,Atom_UnipedalDistalFootCircle,compute_shoelace_signed_area,estimate_ego_hallux_rel_stance_xy,summarize_brush_audit
SUBCONSCIOUS_ATOMS_VERSION='1.8.1'
FREE_AIR_SPRING_GATE_SOLE_N=1.0
_INT_KEYS=('int_x','int_y','int_prx','int_pry','int_rz')
class Atom_QuietBipedalReset(ReadOnlySubconsciousBlock):
 (CLASS_ID,INHERITANCE_LAYER,MOTION_MATURITY)=('Atom_QuietBipedalReset','Human','invariante_multi_move')
 DEFAULT_PARAMS={'phase_label':'P5_true_bipedal_center_reset','min_dwell_s':0.95,'capture_p0_baseline':False,'re_tare_from_current':False,'is_final_stand':False,'max_force_diff_n':22.0,'max_com_x_m':0.014,'max_vel_x_mps':0.025}
 DOF_SIGNATURE=('legs_bilateral_16dof','spine_3syn','neck_3dof')
 def start(self,ctx:dict,q_now:dict,bal_now=None,organism=None):
  (ctx['t_phase'],ctx['qbr_settle_s'],ctx['qbr_idk'],ctx['snap_q'])=(0.0,0.0,0.0,dict(q_now))
  ctx['qbr_rz_hold']={'L':float(q_now.get('hip_L_rz',0.0)),'R':float(q_now.get('hip_R_rz',0.0))}
  ctx['qbr_diag_susp']=init_2d_diagonal_suspension_state(ctx,organism,q_now,bal_now,bool(self._params.get('re_tare_from_current',False)))if organism is not None else{'ready':False}
 def step(self,organism,timeline,ctx:dict,spine_servo=None,pillar_servo=None):
  (p,dt)=(self._params,ctx['dt'])
  (bal,soles,prop)=(organism.get_balance_loss(),organism.get_sole_sense(),organism.get_proprioception())
  (q,qd,sw)=(prop.qpos,prop.qvel,ctx['w_tot']/588.6)
  retare=bool(p.get('re_tare_from_current',False))
  st_d=ctx.get('qbr_diag_susp')
  if not isinstance(st_d,dict)or not st_d.get('ready'):
   (ctx['qbr_settle_s'],ctx['qbr_idk'])=(0.0,0.0)
   st_d=init_2d_diagonal_suspension_state(ctx,organism,q,bal,retare)
  update_ego_velocities(ctx,bal,q,soles)
  ctx['t_phase']+=dt
  dc=max(0.0,1.0-dt/0.1)
  ctx['int_x_sh']=0.0
  for ik in _INT_KEYS:
   ctx[ik]=0.0 if abs(ctx[ik])<1e-05 else ctx[ik]*dc
  ctx['rz_latched']['L']=ctx['rz_latched']['R']=False
  (dx_lr,dy_lr)=(float(prop.left_rel_right_xy_m[0]),float(prop.left_rel_right_xy_m[1]))
  is_geom_diag=abs(dy_lr)>0.06
  is_pose_diag=getattr(organism,'_pose_mode','neutral_stand')in('diagonal_stand_L_fwd','diagonal_stand_R_fwd')
  is_diag=is_geom_diag or is_pose_diag
  q_ent=st_d.get('q_ent')or ctx.get('snap_q')or q
  (ke_l,ke_r)=(float(q_ent.get('knee_L_rx',0.0)),float(q_ent.get('knee_R_rx',0.0)))
  sprung_par=retare and(not bool(p.get('capture_p0_baseline',False)))and(not is_diag)and(max(ke_l,ke_r)>0.105 or max(abs(float(q_ent.get('hip_L_rz',0.0))),abs(float(q_ent.get('hip_R_rz',0.0))))>0.06)
  if is_geom_diag and(not is_pose_diag):
   cmd=compute_2d_diagonal_bipedal_suspension_cmd(organism,bal,soles,prop,ctx,st_d,spine_servo=spine_servo)
  else:
   cmd=organism.get_bipedal_stand_reflex()
   if retare or is_diag:
    vm=ctx['vel_rel']['mid']
    (dvx,dvy)=(float(vm[0])-float(bal.com_vel_xy[0]),float(vm[1])-float(bal.com_vel_xy[1]))
    (rz_h,pwz,sb_rz)=(ctx.get('qbr_rz_hold')or{'L':0.0,'R':0.0},float(bal.pelvis_omega[2]),cos_ramp(ctx['t_phase']/0.45))
    ec=st_d.get('entry_cmd')or{}
    if sprung_par:
     ef_lr=(float(soles.left_n)-float(soles.right_n))/max(ctx['w_tot'],200.0)
     ctx['qbr_idk']=clamp(float(ctx.get('qbr_idk',0.0))+0.24*sb_rz*ef_lr*dt,-0.032,0.032)
     (k_mid,dk_lr)=(clamp(0.5*(ke_l+ke_r),0.025,0.22),sb_rz*clamp(0.22*ef_lr+ctx['qbr_idk'],-0.04,0.04))
    for s in('L','R'):
     rz_g=(1.0-sb_rz)*float(rz_h.get(s,0.0))+sb_rz*closed_chain_stance_hip_rz_target(ctx,q,s,gain=0.95 if not is_diag else 0.75,max_corr_rad=0.22,relax_ankle=not is_diag)
     cmd[f'ankle_{s}_rx']=float(cmd.get(f'ankle_{s}_rx',0.0))-87.5*dvy
     cmd[f'ankle_{s}_ry']=float(cmd.get(f'ankle_{s}_ry',0.0))+77.5*dvx
     cmd[f'hip_{s}_rz']=56.0*(rz_g-float(q[f'hip_{s}_rz']))+14.0*pwz-6.0*float(qd[f'hip_{s}_rz'])
     if sprung_par:
      ke_s=ke_l if s=='L' else ke_r
      kg_s=(1.0-sb_rz)*ke_s+sb_rz*k_mid+(dk_lr if s=='L' else-dk_lr)
      tk0=clamp(float(ec.get(f'knee_{s}_rx',-3.5*sw)),-24.0*sw,10.0*sw)
      cmd[f'knee_{s}_rx']=tk0-45.0*sw*math.sin(float(q[f'knee_{s}_rx'])-ke_s)+56.0*sw*(kg_s-float(q[f'knee_{s}_rx']))-24.0*float(qd[f'knee_{s}_rx'])
    if sprung_par:
     if spine_servo is not None:
      cmd.update(spine_servo.compute(organism,bal,q,qd,float(bal.com_rel_midfoot_xy[0]),ctx['spine_rz_keys']))
     if ec and ctx['t_phase']<0.22:
      sb_e=cos_ramp(ctx['t_phase']/0.22)
      for(kl,vl)in list(cmd.items()):
       if kl in ec and(not kl.startswith(('clav_','sh_','elbow_','forearm_','wrist_'))):
        cmd[kl]=(1.0-sb_e)*float(ec[kl])+sb_e*float(vl)
  ctx['prev_bipedal_cmd']=dict(cmd)
  hw=0.5*ctx['w_tot']
  pads_ok=soles.left_n>175.0*sw and soles.right_n>175.0*sw if retare or is_diag else all((v>35.0*sw for v in soles.pads_n.values()))
  raw_fd=float(p['max_force_diff_n'])
  fd_lim=((26.0 if raw_fd<=26.5 else max(22.0,raw_fd-4.0))if sprung_par else((38.0 if raw_fd<=22.5 else max(22.0,raw_fd-5.0))if retare or is_diag else raw_fd))*sw
  (cxtol,vxtol)=(max(float(p['max_com_x_m']),0.028 if retare or is_diag else 0.0),max(float(p['max_vel_x_mps']),0.035 if retare or is_diag else 0.0))
  in_band=pads_ok and abs(soles.left_n-soles.right_n)<=fd_lim and(abs(bal.com_rel_midfoot_xy[0])<=cxtol)and(abs(ctx['vel_rel']['mid'][0])<=vxtol)
  ctx['qbr_settle_s']=float(ctx.get('qbr_settle_s',0.0))+dt if in_band else 0.0
  done=False
  if ctx['t_phase']>=float(p['min_dwell_s'])and in_band and(ctx['qbr_settle_s']>=(0.08 if retare or is_diag else 0.0)):
   for ik in _INT_KEYS:
    ctx[ik]=0.0
   leg_now={s:(float(q[f'hip_{s}_rx']),float(q[f'knee_{s}_rx']),float(q[f'ankle_{s}_rx']))for s in('L','R')}
   rz_now={'L':float(q.get('hip_L_rz',0.0)),'R':float(q.get('hip_R_rz',0.0))}
   if p['capture_p0_baseline']or retare or is_geom_diag:
    rz_corr={s:closed_chain_stance_hip_rz_target(ctx,q,s,gain=1.0 if not is_diag else 0.85,max_corr_rad=0.24,relax_ankle=not is_diag)for s in('L','R')}
    ctx['stance_2d_tare']={'q_2d':dict(q),'leg_2d':dict(leg_now),'prx_2d':float(bal.pelvis_pitch_rad),'pry_2d':float(bal.pelvis_roll_rad),'com_mid_xy':(float(bal.com_rel_midfoot_xy[0]),float(bal.com_rel_midfoot_xy[1])),'dx_lr':dx_lr,'dy_lr':dy_lr,'hip_rz_tare':dict(rz_corr),'is_diagonal':bool(is_diag)}
    ctx['tare_hip_rz']=dict(rz_corr)
    if p['capture_p0_baseline']and(not is_diag)and(not retare):
     init_closed_chain_ego_heading(ctx,bal,q,reset_corridor_ref=True)
     ctx['tare_hip_rz']=dict(rz_now)
     (ctx['after_p0_cold_start'],ctx['tare_prx'])=(True,float(bal.pelvis_pitch_rad))
     (ctx['neut_leg'],ctx['dx_lr0'],ctx['dy_lr0'])=(dict(leg_now),dx_lr,dy_lr)
     ctx['p0_baseline']={'neut_leg':dict(leg_now),'tare_prx':float(bal.pelvis_pitch_rad),'dx_lr0':dx_lr,'dy_lr0':dy_lr,'is_parallel_calibrated':True}
     ctx['p0_actively_calibrated']=True
    else:
     ctx['after_p0_cold_start']=False
   if p['is_final_stand']:
    ctx['audit']['final_stand_recovered']=True
   elif not p['capture_p0_baseline']:
    (ctx['after_p0_cold_start'],ctx['audit']['center_reset_integrators_zero'])=(False,True)
   done=True
  return(cmd,(hw,hw),['arms_L_R_0Nm'],str(p['phase_label']),done)
class Atom_ShiftToSingleSupport(ReadOnlySubconsciousBlock):
 (CLASS_ID,INHERITANCE_LAYER,MOTION_MATURITY)=('Atom_ShiftToSingleSupport','Human','invariante_multi_move')
 DEFAULT_PARAMS={'stance_side':'R','shift_duration_s':2.05,'left_cold_start_duration_s':2.15,'auto_left_cold_margin':True,'in_shift_pelvic_roll_rad':0.009,'unweight_pelvic_hike_rad':0.024,'codman_latch_sole_n':55.0,'overhang_gate_sole_n':6.5,'overhang_coeff':0.35,'unloading_gate_n':5.0,'unloading_dwell_s':0.1,'exit_clearance_m':0.015,'feeler_handoff_mode':False}
 DOF_SIGNATURE=('stance_leg_8dof','unloading_leg_8dof')
 def __init__(self,**override_params):
  exp_dur='shift_duration_s' in override_params
  if override_params.get('feeler_handoff_mode'):
   for(k_fh,v_fh)in(('shift_duration_s',1.85),('unweight_pelvic_hike_rad',0.0),('unloading_gate_n',8.5),('unloading_dwell_s',0.06),('exit_clearance_m',0.0)):
    override_params.setdefault(k_fh,v_fh)
   exp_dur=True
  super().__init__(**override_params)
  object.__setattr__(self,'_explicit_shift_dur',exp_dur)
 def start(self,ctx:dict,q_now:dict,bal_now):
  st=self._params['stance_side']
  if bool(self._params.get('feeler_handoff_mode',False))and isinstance(ctx,dict):
   s2d=ctx.get('stance_2d_tare')or{}
   dy_lr_t=float(s2d.get('dy_lr',0.0))
   if st=='L' and dy_lr_t<-0.11 or(st=='R' and dy_lr_t>0.11):
    raise ValueError('D2-NO-GO VIOLATION: Atom_ShiftToSingleSupport(feeler_handoff_mode=True) onto anterior leg in staggered diagonal stance is blacklisted (SWM-3D-HEEL-OFF-TRADEOFF-001)!')
  rxy=bal_now.com_rel_right_xy if st=='R' else bal_now.com_rel_left_xy
  (ctx['subphase'],ctx['t_phase'],ctx['int_x_sh'])=('shift',0.0,0.0)
  (ctx['unload_dwell_s'],ctx['feeler_dwell_s'],ctx['al_unw'])=(0.0,0.0,0.0)
  (ctx['h_sw_planted'],ctx['k_sw_planted'])=({'L':q_now['hip_L_rx'],'R':q_now['hip_R_rx']},{'L':q_now['knee_L_rx'],'R':q_now['knee_R_rx']})
  ctx['snap_q']=dict(q_now,cx0=rxy[0],cy0=rxy[1])
  if ctx.get('footwear_mode','barefoot')!='flat_shoe' and(not bool(ctx.get('after_p0_cold_start',False)))and abs(float(q_now.get(f'hip_{st}_rz',0.0))+float(q_now.get(f'ankle_{st}_rz',0.0)))>0.05:
   (ctx['tare_hip_rz'][st],ctx['rz_latched'][st])=(float(q_now[f'hip_{st}_rz']),True)
 def step(self,organism,timeline,ctx:dict,spine_servo:Servo_PlumbedSpineAndNeck,pillar_servo:Servo_UnipedalSphericalPillar):
  (p,ef)=(self._params,read_unipedal_ego_frame(organism,ctx,self._params['stance_side']))
  (st,sw,q,qd,dt,w_tot,sw_sc)=(ef.st,ef.sw,ef.q,ef.qd,ef.dt,ef.w_tot,ef.scale_w)
  ov_c=float(p['overhang_coeff'])
  if ef.fn_sw<float(p['codman_latch_sole_n'])*sw_sc and(not ctx['rz_latched'][st]):
   (ctx['tare_hip_rz'][st],ctx['rz_latched'][st])=(q[f'hip_{st}_rz'],True)
  (cmd,relaxed)=({},['arms_L_R_0Nm'])
  if ctx['subphase']=='shift':
   ph_lbl='P1a_flat_sole_shift_onto_right' if st=='R' else 'P6a_flat_sole_shift_onto_left'
   cold_l=st=='L' and bool(p.get('auto_left_cold_margin',True))and(not getattr(self,'_explicit_shift_dur',False))
   (T_sh,xg)=(float(p['left_cold_start_duration_s']if cold_l else p['shift_duration_s']),ef.st_sign*0.002)
   (xr,vr,ar)=min_jerk(ctx['t_phase'],T_sh,ctx['snap_q']['cx0'],xg)
   (sp,ss,ex)=(clamp(ctx['t_phase']/T_sh,0.0,1.0),cos_ramp(clamp(ctx['t_phase']/T_sh,0.0,1.0)),ef.cx_st-xr)
   if sp>0.55 and abs(ex)<0.03:
    ctx['int_x_sh']=clamp(ctx['int_x_sh']+ex*dt,-0.04,0.04)
   xcop=xr-ar/ef.w0_sq+2.25*(ex+(ef.vx_st-vr)/ef.w0)+0.55*ctx['int_x_sh']
   w_sw_d=clamp(xcop*-ef.st_sign/ef.span_x,0.0,1.0)
   w_st_d=1.0-w_sw_d
   exp_s=(w_tot*w_sw_d,w_tot*w_st_d)if st=='R' else(w_tot*w_st_d,w_tot*w_sw_d)
   tfn=max(ef.soles.total_n,250.0*sw_sc)
   trem=w_tot*(xcop-ef.fn_sw/tfn*(-ef.st_sign*ef.span_x))
   fh_m=bool(p.get('feeler_handoff_mode',False))
   lim_st=max(2.0*sw_sc,20.5*sw_sc*(ef.fn_st/w_tot))
   lim_sw=min(16.0*sw_sc,0.024*max(0.0,ef.fn_sw))if fh_m and ef.fn_sw<28.0*sw_sc else max(0.4*sw_sc,20.5*sw_sc*(ef.fn_sw/w_tot))
   if fh_m and ef.fn_sw<22.0*sw_sc and(ef.fn_st>=0.85*w_tot):
    relaxed=[f'leg_{sw}_tactile_feeler','arms_L_R_0Nm']
   dy_sw_st=float(ef.ank_rel_st_xy[1])
   al_st=float(q[f'hip_{st}_rz'])+float(q[f'ankle_{st}_rz'])
   ch_k=max(float(ctx['snap_q'].get(f'knee_{st}_rx',0.0)),float(ctx['snap_q'].get(f'knee_{sw}_rx',0.0)))>0.065
   ch_y=ctx.get('footwear_mode','barefoot')!='flat_shoe' and(not bool(ctx.get('after_p0_cold_start',False)))and(abs(al_st)>0.05 or abs(dy_sw_st)>0.015 or ch_k)
   if ch_y:
    lim_st=max(2.2*sw_sc,19.2*sw_sc*(ef.fn_st/w_tot))
   is_dg=abs(dy_sw_st)>0.06 or ch_y
   if is_dg:
    (yr,vyr,ayr)=min_jerk(ctx['t_phase'],T_sh,ctx['snap_q']['cy0'],-0.043)
    ey=ef.cy_st-yr
    ycop_st=yr-ayr/ef.w0_sq+(w_tot+460.0*sw_sc)/w_tot*ey+175.0*sw_sc/w_tot*(ef.vy_st-vyr)
    w_sw_m=clamp(ef.fn_sw/tfn,0.0,0.95)
    tax_tot=w_tot*(w_sw_m*dy_sw_st-ycop_st)
    fst_c=clamp(ef.fn_st,55.0*sw_sc,1.25*w_tot)
    tax_st=clamp((w_st_d if not ch_y else clamp(ef.fn_st/tfn,0.25,1.0))*tax_tot,-0.042*fst_c,0.115*fst_c)-22.0*qd[f'ankle_{st}_rx']
    ch_par=ch_y and abs(dy_sw_st)<=0.06
    k0_end=max(ef.k0_st,0.125 if ch_par else(0.105 if ch_y else 0.185))
    k_st_s0=float(ctx['snap_q'].get(f'knee_{st}_rx',ef.k0_st))
    k_sw_s0=float(ctx['snap_q'].get(f'knee_{sw}_rx',ef.k0_sw))
    if ch_par:
     k_pair=(1.0-ss)*(0.5*(k_st_s0+k_sw_s0))+ss*k0_end
     w_lat_k=cos_ramp((ef.fn_sw-25.0*sw_sc)/(55.0*sw_sc))
     dk_lat=w_lat_k*clamp(-0.75*ef.st_sign*ex,-0.032,0.032)
     k0_sh=max(0.085,k_pair+0.5*dk_lat)
     if ef.fn_sw>24.0*sw_sc:
      ctx['k_sw_planted'][sw]=max(0.085,k_pair-0.5*dk_lat)
    else:
     k0_sh=(1.0-ss)*k_st_s0+ss*k0_end
   else:
    ch_par=False
    ey=ef.cy_st-(ctx['snap_q']['cy0']+ss*(-0.043-ctx['snap_q']['cy0']))
    tax_tot=w_tot*-ef.cy_st-480.0*sw_sc*ey-175.0*sw_sc*ef.vy_st
    tax_st=w_st_d*tax_tot-22.0*qd[f'ankle_{st}_rx']
    k0_sh=max(ef.k0_st,0.015)
   pry_r=ef.st_sign*float(p['in_shift_pelvic_roll_rad'])*ss
   if ef.fn_sw>30.0*sw_sc:
    ctx['h_sw_planted'][sw]=q[f'hip_{sw}_rx']
    if not ch_par:
     ctx['k_sw_planted'][sw]=q[f'knee_{sw}_rx']if not ch_y else min(ctx['k_sw_planted'][sw],q[f'knee_{sw}_rx'])
   (wcs,fair)=(clamp((ef.fn_sw-12.0*sw_sc)/(55.0*sw_sc),0.0,1.0),clamp(1.0-ef.fn_sw/FREE_AIR_SPRING_GATE_SOLE_N,0.0,1.0))
   (afrx,afry)=level_ankle_targets(q,sw,ef.prx,ef.pry)
   tbal=-20.0*sw_sc*cos_ramp((ef.fn_sw-25.0*sw_sc)/(40.0*sw_sc))*(ef.ball_ratio_sw-0.35)
   unw_g=clamp(1.0-ef.fn_sw/(float(p['overhang_gate_sole_n'])*sw_sc),0.0,1.0)
   tover=unw_g*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=ov_c)
   h_sw_rx=wcs*(0.5*ef.m_hat*9.81*-ef.hy+110.0*sw_sc*ef.prx_err)+(1.0-wcs)*(55.0*sw_sc*(ctx['h_sw_planted'][sw]-q[f'hip_{sw}_rx']))-9.5*qd[f'hip_{sw}_rx']
   h_sw_ry=wcs*(90.0*sw_sc*(ef.pry-pry_r))+tover+fair*(65.0*(q[f'hip_{st}_ry']-q[f'hip_{sw}_ry']))-(8.0*wcs+2.0*(1.0-wcs)+6.0*fair)*qd[f'hip_{sw}_ry']
   sbr=pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'],h_sw_rx,w_tot=w_tot)
   tay_st_p=lim_st*math.tanh(trem*(ef.fn_st/tfn)/max(lim_st,0.0001))
   if ch_y:
    (tax_c,tay_c)=(tax_st+22.0*qd[f'ankle_{st}_rx'],tay_st_p)
    (ca,sa_r)=(math.cos(al_st),math.sin(al_st))
    tax_cmd=ca*tax_c+sa_r*tay_c-22.0*qd[f'ankle_{st}_rx']
    tay_cmd=clamp(-sa_r*tax_c+ca*tay_c,-lim_st,lim_st)-16.0*qd[f'ankle_{st}_ry']
    w_hike=cos_ramp(ctx['t_phase']/0.35)*w_st_d
    rz_sw_cmd=-35.0*wcs*(float(q[f'hip_{sw}_rz'])-float(ctx['snap_q'].get(f'hip_{sw}_rz',0.0)))-18.0*fair*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz']
   else:
    (tax_cmd,tay_cmd,w_hike,rz_sw_cmd)=(tax_st,tay_st_p-16.0*qd[f'ankle_{st}_ry'],w_st_d,-18.0*fair*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz'])
   cmd.update({f'ankle_{st}_rx':tax_cmd,f'ankle_{st}_ry':tay_cmd,f'ankle_{st}_rz':-55.0*q[f'ankle_{st}_rz']-6.0*qd[f'ankle_{st}_rz'],f'mtp_{st}_rx':0.048*max(0.0,(tax_cmd+2.0*sw_sc)/0.145)-45.0*q[f'mtp_{st}_rx']-3.5*qd[f'mtp_{st}_rx'],f'knee_{st}_rx':360.0*sw_sc*(k0_sh-q[f'knee_{st}_rx'])-36.0*qd[f'knee_{st}_rx'],f'ankle_{sw}_rx':wcs*(clamp((w_sw_m if ch_y else w_sw_d)*tax_tot,-0.038*max(ef.fn_sw,20.0),0.11*max(ef.fn_sw,20.0))+tbal if is_dg else w_sw_d*tax_tot+tbal)+fair*(14.0*(afrx-q[f'ankle_{sw}_rx']))-(14.0*wcs+3.0)*qd[f'ankle_{sw}_rx'],f'ankle_{sw}_ry':wcs*lim_sw*math.tanh(trem*(ef.fn_sw/tfn)/max(lim_sw,0.0001))+fair*(12.0*(afry-q[f'ankle_{sw}_ry']))-(10.0*wcs+2.5)*qd[f'ankle_{sw}_ry'],f'ankle_{sw}_rz':-(35.0*wcs+16.0*fair)*q[f'ankle_{sw}_rz']-2.5*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-20.0*q[f'mtp_{sw}_rx']-2.0*qd[f'mtp_{sw}_rx'],f'knee_{sw}_rx':(320.0*wcs+75.0*(1.0-wcs))*sw_sc*(max(ctx['k_sw_planted'][sw],0.085 if ch_y else 0.008)-q[f'knee_{sw}_rx'])-(32.0*wcs+9.0*(1.0-wcs))*qd[f'knee_{sw}_rx'],f'hip_{sw}_rx':h_sw_rx,f'hip_{sw}_ry':h_sw_ry,f'hip_{sw}_rz':rz_sw_cmd,f'hip_{st}_rx':(0.5+0.5*ss)*ef.m_hat*9.81*-ef.hy+unw_g*sbr+180.0*sw_sc*ef.prx_err+28.0*ef.pw[0]-6.5*qd[f'hip_{st}_rx'],f'hip_{st}_ry':-ef.st_sign*(55.9*sw_sc)*w_hike-unw_g*h_sw_ry+220.0*sw_sc*(ef.pry-pry_r)+34.0*ef.pw[1]-6.5*qd[f'hip_{st}_ry'],f'hip_{st}_rz':-90.0*(q[f'hip_{st}_rz']-ctx['tare_hip_rz'][st])+18.0*ef.pw[2]-7.5*qd[f'hip_{st}_rz']if ctx['rz_latched'][st]else 16.0*ef.pw[2]-6.5*qd[f'hip_{st}_rz']})
   cmd.update(spine_servo.compute(organism,ef.bal,q,qd,ex,ctx['spine_rz_keys']))
   if ctx['t_phase']<0.16:
    sb=cos_ramp(ctx['t_phase']/0.16)
    for(ka,pv)in ctx['prev_bipedal_cmd'].items():
     if ka in cmd:
      cmd[ka]=(1.0-sb)*pv+sb*cmd[ka]
   r_set=ctx['t_phase']>=max(1.45,0.78*T_sh)and ef.fn_st>=565.0*sw_sc and(abs(ef.cx_st-xg)<=0.012)and(abs(ef.vx_st)<=0.025)
   r_tim=ctx['t_phase']>=T_sh and ef.fn_st>=555.0*sw_sc and(abs(ef.cx_st-xg)<=0.016)and(abs(ef.vx_st)<=0.03)
   if bool(p.get('feeler_handoff_mode',False)):
    f_ok=ef.fn_st>=0.965*w_tot and 0.5<=ef.fn_sw<=10.5*sw_sc and(not is_dg or float(ef.soles.pads_n.get(f'heel_{sw}',0.0))<2.0*sw_sc)and(ef.ego_clr_sw<=0.0035)and(abs(ef.cx_st)<=0.018)and(abs(ef.vx_st)<=0.035)
    ctx['feeler_dwell_s']=ctx.get('feeler_dwell_s',0.0)+dt if f_ok else max(0.0,ctx.get('feeler_dwell_s',0.0)-0.5*dt)
    if ctx['feeler_dwell_s']>=float(p['unloading_dwell_s']):
     if not ctx['rz_latched'][st]:
      (ctx['tare_hip_rz'][st],ctx['rz_latched'][st])=(q[f'hip_{st}_rz'],True)
     (ctx['int_x'],ctx['int_x_sh'],ctx['after_p0_cold_start'])=(clamp(ctx['int_x_sh'],-0.04,0.04),0.0,False)
     ctx['handoff']={'cx_st':clamp(ef.cx_st,-0.014,0.014),'cy_st':clamp(ef.cy_st,-0.056,-0.025),'pry':clamp(ef.pry,-0.022,0.022)}
     return(cmd,exp_s,relaxed,ph_lbl,True)
   if r_set or r_tim:
    (ctx['int_x'],ctx['int_x_sh'],ctx['subphase'],ctx['t_phase'])=(clamp(ctx['int_x_sh'],-0.04,0.04),0.0,'unweight',0.0)
    (ctx['unload_dwell_s'],ctx['al_unw'],ctx['snap_q'])=(0.0,0.0,dict(q,pry_start=pry_r))
   return(cmd,exp_s,relaxed,ph_lbl,False)
  ph_lbl='P1b_vertical_unweight_left_lt_5n' if st=='R' else 'P6b_vertical_unweight_right_lt_5n'
  dy_sw_st=float(ef.ank_rel_st_xy[1])
  al_u_st=float(q[f'hip_{st}_rz'])+float(q[f'ankle_{st}_rz'])
  ch_ku=max(float(ctx['snap_q'].get(f'knee_{st}_rx',0.0)),float(ctx['snap_q'].get(f'knee_{sw}_rx',0.0)))>0.065
  ch_yu=ctx.get('footwear_mode','barefoot')!='flat_shoe' and(not bool(ctx.get('after_p0_cold_start',False)))and(abs(al_u_st)>0.05 or abs(dy_sw_st)>0.015 or ch_ku)
  (is_dg,fh_m)=(abs(dy_sw_st)>0.06 or ch_yu,bool(p.get('feeler_handoff_mode',False)))
  if fh_m and ef.fn_sw<22.0*sw_sc and(ef.fn_st>=0.85*w_tot):
   relaxed=[f'leg_{sw}_tactile_feeler','arms_L_R_0Nm']
  (xg,yg)=(ef.st_sign*0.002,-0.044)
  (ex,ey)=(ef.cx_st-xg,ef.cy_st-yg)
  pry_s=ctx['snap_q'].get('pry_start',ef.st_sign*float(p['in_shift_pelvic_roll_rad']))
  pry_r=pry_s+(ef.st_sign*float(p['unweight_pelvic_hike_rad'])-pry_s)*cos_ramp(ctx['t_phase']/0.42)
  if abs(ex)<0.025:
   ctx['int_x']=clamp(ctx['int_x']+ex*dt,-0.05,0.05)
  if abs(ey)<0.03:
   ctx['int_y']=clamp(ctx['int_y']+ey*dt,-0.05,0.05)
  (ctx['int_prx'],ctx['int_pry'])=(clamp(ctx['int_prx']+ef.prx_err*dt,-0.14,0.14),clamp(ctx['int_pry']+(ef.pry-pry_r)*dt,-0.12,0.12))
  if ctx['rz_latched'][st]:
   ctx['int_rz']=clamp(ctx['int_rz']+(q[f'hip_{st}_rz']-ctx['tare_hip_rz'][st])*dt,-0.08,0.08)
  if ef.fn_sw>0.5:
   ctx['al_unw']=min(0.28,ctx['al_unw']+0.42*dt)
  elif ef.ego_clr_sw<float(p['exit_clearance_m'])+0.001:
   ctx['al_unw']=min(0.28,ctx['al_unw']+0.18*dt)
  (al_u,tfn,alim)=(ctx['al_unw'],max(ef.soles.total_n,250.0*sw_sc),20.5*sw_sc)
  xcop=xg+2.3*(ex+ef.vx_st/ef.w0)+0.55*ctx['int_x']
  trem=w_tot*(xcop-ef.fn_sw/tfn*(-ef.st_sign*ef.span_x))
  tax_raw_b=w_tot*-ef.cy_st-490.0*sw_sc*ey-180.0*sw_sc*ef.vy_st-35.0*sw_sc*ctx['int_y']
  fst_cb=clamp(ef.fn_st,55.0*sw_sc,1.25*w_tot)
  tax_st=(clamp(tax_raw_b,-0.042*fst_cb,0.115*fst_cb)if is_dg else tax_raw_b)-24.0*qd[f'ankle_{st}_rx']
  sk_u=cos_ramp(ctx['t_phase']/0.48)
  k0_unw=(1.0-sk_u)*float(ctx['snap_q'].get(f'knee_{st}_rx',ef.k0_st))+sk_u*max(ef.k0_st,0.025)if is_dg else max(ef.k0_st,0.018)
  (hs_sw,ks_sw)=(ctx['snap_q'][f'hip_{sw}_rx'],max(ctx['snap_q'][f'knee_{sw}_rx'],0.01))
  (fair,unw_g)=(clamp(1.0-ef.fn_sw/FREE_AIR_SPRING_GATE_SOLE_N,0.0,1.0),clamp(1.0-ef.fn_sw/(float(p['overhang_gate_sole_n'])*sw_sc),0.0,1.0))
  h_sw_rx=108.0*sw_sc*(hs_sw-al_u-q[f'hip_{sw}_rx'])-10.0*qd[f'hip_{sw}_rx']
  h_sw_ry=unw_g*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=ov_c)+85.0*fair*(q[f'hip_{st}_ry']-q[f'hip_{sw}_ry'])-(2.5+6.0*fair)*qd[f'hip_{sw}_ry']
  tk_unw=95.0*sw_sc*(ks_sw+2.0*al_u-q[f'knee_{sw}_rx'])-9.5*qd[f'knee_{sw}_rx']
  (afrx,afry)=level_ankle_targets(q,sw,ef.prx,ef.pry)
  sbr=pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'],h_sw_rx,w_tot=w_tot)
  tay_u_p=alim*math.tanh(trem/alim)
  if ch_yu:
   (tx_uc,ty_uc)=(tax_st+24.0*qd[f'ankle_{st}_rx'],tay_u_p)
   (cau,sau)=(math.cos(al_u_st),math.sin(al_u_st))
   tax_u_cmd=cau*tx_uc+sau*ty_uc-24.0*qd[f'ankle_{st}_rx']
   tay_u_cmd=clamp(-sau*tx_uc+cau*ty_uc,-alim,alim)-16.0*qd[f'ankle_{st}_ry']
  else:
   (tax_u_cmd,tay_u_cmd)=(tax_st,tay_u_p-16.0*qd[f'ankle_{st}_ry'])
  cmd.update({f'ankle_{st}_rx':tax_u_cmd,f'ankle_{st}_ry':tay_u_cmd,f'ankle_{st}_rz':-62.0*q[f'ankle_{st}_rz']-6.5*qd[f'ankle_{st}_rz'],f'mtp_{st}_rx':0.05*max(0.0,(tax_st+2.5*sw_sc)/0.145)-45.0*q[f'mtp_{st}_rx']-3.5*qd[f'mtp_{st}_rx'],f'knee_{st}_rx':380.0*sw_sc*(k0_unw-q[f'knee_{st}_rx'])-38.0*qd[f'knee_{st}_rx'],f'hip_{sw}_rx':h_sw_rx,f'hip_{sw}_ry':h_sw_ry,f'hip_{sw}_rz':-(28.0*fair)*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz'],f'knee_{sw}_rx':tk_unw,f'ankle_{sw}_rx':(6.0+16.0*fair)*(afrx-q[f'ankle_{sw}_rx'])-2.4*qd[f'ankle_{sw}_rx'],f'ankle_{sw}_ry':16.0*fair*(afry-q[f'ankle_{sw}_ry'])-1.8*qd[f'ankle_{sw}_ry'],f'ankle_{sw}_rz':-(16.0*fair)*q[f'ankle_{sw}_rz']-1.6*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-14.0*q[f'mtp_{sw}_rx']-1.4*qd[f'mtp_{sw}_rx'],f'hip_{st}_rx':ef.m_hat*9.81*-ef.hy+sbr+205.0*sw_sc*ef.prx_err+90.0*sw_sc*ctx['int_prx']+30.0*ef.pw[0]-6.5*qd[f'hip_{st}_rx'],f'hip_{st}_ry':-ef.st_sign*(55.9*sw_sc)-h_sw_ry+230.0*sw_sc*(ef.pry-pry_r)+65.0*sw_sc*ctx['int_pry']+35.0*ef.pw[1]-6.5*qd[f'hip_{st}_ry'],f'hip_{st}_rz':-90.0*(q[f'hip_{st}_rz']-ctx['tare_hip_rz'][st])-28.0*ctx['int_rz']+18.0*ef.pw[2]-7.5*qd[f'hip_{st}_rz']if ctx['rz_latched'][st]else 16.0*ef.pw[2]-6.5*qd[f'hip_{st}_rz']})
  cmd.update(spine_servo.compute(organism,ef.bal,q,qd,ex,ctx['spine_rz_keys']))
  if ctx['rz_latched'][st]:
   ak='max_abs_hip_R_rz_unipedal_rad' if st=='R' else 'max_abs_hip_L_rz_unipedal_rad'
   ctx['audit'][ak]=max(ctx['audit'][ak],abs(q[f'hip_{st}_rz']))
  ctx['unload_dwell_s']=ctx['unload_dwell_s']+dt if ef.fn_sw<float(p['unloading_gate_n'])*sw_sc and ef.fn_st>565.0*sw_sc and(0.18<=ef.ball_ratio_st<=0.8)else 0.0
  done=ctx['unload_dwell_s']>=float(p['unloading_dwell_s'])and ef.fn_sw==0.0 and(ef.ego_clr_sw>=float(p['exit_clearance_m']))and(abs(ef.cx_st-xg)<=0.015)and(abs(ef.vx_st)<=0.032)
  if fh_m and(not done):
   f_ok=ef.fn_st>=0.965*w_tot and 0.5<=ef.fn_sw<=10.5*sw_sc and(not is_dg or float(ef.soles.pads_n.get(f'heel_{sw}',0.0))<2.0*sw_sc)and(not is_dg or sk_u>=0.65)and(ef.ego_clr_sw<=0.0035)and(abs(ef.cx_st)<=0.018)and(abs(ef.vx_st)<=0.035)
   ctx['feeler_dwell_s']=ctx.get('feeler_dwell_s',0.0)+dt if f_ok else max(0.0,ctx.get('feeler_dwell_s',0.0)-0.5*dt)
   if ctx['feeler_dwell_s']>=float(p['unloading_dwell_s']):
    done=True
  if done:
   if not ctx['rz_latched'][st]:
    (ctx['tare_hip_rz'][st],ctx['rz_latched'][st])=(q[f'hip_{st}_rz'],True)
   ctx['audit']['left_unloaded_before_lift' if st=='R' else 'right_unloaded_before_lift']=True
   ctx['after_p0_cold_start']=False
   ctx['handoff']={'k_guard':q[f'knee_{sw}_rx'],'tau_k0':tk_unw,'cx_st':clamp(ef.cx_st,-0.014,0.014),'cy_st':clamp(ef.cy_st,-0.056,-0.025),'pry':clamp(ef.pry,-0.022,0.022)}
  return(cmd,(0.0,w_tot)if st=='R' else(w_tot,0.0),relaxed,ph_lbl,done)
class Atom_UnipedalLiftAndHold(ReadOnlySubconsciousBlock):
 (CLASS_ID,INHERITANCE_LAYER,MOTION_MATURITY)=('Atom_UnipedalLiftAndHold','Human','invariante_multi_move')
 DEFAULT_PARAMS={'stance_side':'R','target_clearance_m':0.18,'target_hip_rx_rad':-1.01,'target_hip_ry_offset_rad':0.0,'lift_duration_s':1.5,'min_knee_release_clearance_m':0.025,'hold_duration_s':2.05,'pelvis_push_n':8.0,'overhang_coeff':0.35}
 DOF_SIGNATURE=('hip_sw_rx','hip_sw_ry','hip_sw_rz','ankle_sw_3dof','mtp_sw_rx')
 def start(self,ctx:dict,q_now:dict):
  (ctx['subphase'],ctx['t_phase'],ctx['knee_rel_started'],ctx['t_knee_rel'],ctx['tau_k_rel0'])=('lift',0.0,False,0.0,0.0)
  (ctx['hold_valid_s'],ctx['pulse_triggered'],ctx['snap_q'])=(0.0,False,dict(q_now,**ctx.get('handoff',{})))
 def step(self,organism,timeline,ctx:dict,spine_servo:Servo_PlumbedSpineAndNeck,pillar_servo:Servo_UnipedalSphericalPillar):
  (p,ef)=(self._params,read_unipedal_ego_frame(organism,ctx,self._params['stance_side']))
  (st,sw,q,qd,sw_sc,dt)=(ef.st,ef.sw,ef.q,ef.qd,ef.scale_w,ef.dt)
  sw_w='left' if st=='R' else 'right'
  (xg,yg,pry_r)=(ef.st_sign*0.002,-0.048,ef.st_sign*0.024)
  (t_clr,t_hrx,ry_off,ov_c)=(float(p['target_clearance_m']),float(p['target_hip_rx_rad']),float(p['target_hip_ry_offset_rad']),float(p['overhang_coeff']))
  (cmd,relaxed)=({},['arms_L_R_0Nm'])
  if ctx['subphase']=='lift':
   ph_lbl='P2_lift_left_foot_to_18cm' if st=='R' else 'P7_lift_right_foot_to_18cm'
   if ef.fn_sw>0.1:
    ctx['audit'][f'{sw_w}_graze_after_lift_start']=True
   (sl,h0)=(cos_ramp(ctx['t_phase']/float(p['lift_duration_s'])),ctx['snap_q'][f'hip_{sw}_rx'])
   ht=h0+sl*(t_hrx-h0)
   if sl>0.85 and t_hrx<-0.5:
    ht=clamp(ht-0.9*(t_clr-ef.ego_clr_sw),t_hrx-0.06,t_hrx+0.08)
   cmd[f'hip_{sw}_rx']=26.5*sw_sc*math.sin(clamp(ht,-1.2,0.52))+115.0*sw_sc*(ht-q[f'hip_{sw}_rx'])-12.5*qd[f'hip_{sw}_rx']
   cmd[f'hip_{sw}_ry']=(1.0-0.45*sl)*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=ov_c)+95.0*sw_sc*(q[f'hip_{st}_ry']+ry_off-q[f'hip_{sw}_ry'])-8.5*qd[f'hip_{sw}_ry']
   cmd[f'hip_{sw}_rz']=-30.0*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz']
   if not ctx['knee_rel_started']:
    kg=ctx['snap_q'].get('k_guard',q[f'knee_{sw}_rx'])
    tkg=78.0*sw_sc*(kg-q[f'knee_{sw}_rx'])-8.0*qd[f'knee_{sw}_rx']
    (cmd[f'knee_{sw}_rx'],kp_a,toe_m)=(tkg,20.0,0.025)
    if ef.ego_clr_sw>=float(p['min_knee_release_clearance_m']):
     (ctx['knee_rel_started'],ctx['t_knee_rel'],ctx['tau_k_rel0'])=(True,0.0,tkg)
     (ctx['audit'][f'{sw_w}_knee_released_above_25mm'],ctx['audit'][f'{sw_w}_knee_release_ego_clr_mm'])=(True,ef.ego_clr_sw*1000.0)
   else:
    ctx['t_knee_rel']+=dt
    skr=cos_ramp(ctx['t_knee_rel']/0.3)
    (kp_a,toe_m)=(20.0*(1.0-skr)+5.5*skr,0.025*(1.0-skr)+0.018*skr)
    if ctx['t_knee_rel']<0.3:
     cmd[f'knee_{sw}_rx']=(1.0-skr)*ctx['tau_k_rel0']
    else:
     relaxed=['arms_L_R_0Nm',f'knee_{sw}_0Nm_pendulum']
   (ar,ary)=level_ankle_targets(q,sw,ef.prx,ef.pry,pitch_offset=-toe_m)
   cmd.update({f'ankle_{sw}_rx':kp_a*(ar-q[f'ankle_{sw}_rx'])-0.11*kp_a*qd[f'ankle_{sw}_rx'],f'ankle_{sw}_ry':6.0*(ary-q[f'ankle_{sw}_ry'])-0.8*qd[f'ankle_{sw}_ry'],f'ankle_{sw}_rz':-5.0*q[f'ankle_{sw}_rz']-0.6*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-4.0*q[f'mtp_{sw}_rx']-0.4*qd[f'mtp_{sw}_rx']})
   k_free=ctx['knee_rel_started']and ctx['t_knee_rel']>=0.3
   c_ok=t_clr-0.018<=ef.ego_clr_sw<=t_clr+0.016 if t_hrx<-0.5 else ef.ego_clr_sw>=0.04
   if ctx['t_phase']>=float(p['lift_duration_s'])+0.05 and k_free and(ef.fn_sw==0.0)and c_ok and(abs(qd[f'hip_{sw}_rx'])<0.1):
    ctx['audit'][f'hold_ref_cx_{st}']=ef.cx_st
    (ctx['subphase'],ctx['t_phase'],ctx['hold_valid_s'],ctx['pulse_triggered'],ctx['snap_q'])=('hold',0.0,0.0,False,dict(q))
  else:
   (ph_lbl,pm)=('P3_hold_left_18cm_with_8n_pelvis_pulse' if st=='R' else 'P8_hold_right_18cm_with_8n_pelvis_pulse',float(p['pelvis_push_n']))
   if not ctx['pulse_triggered']and pm>0.0 and(timeline is not None):
    timeline.trigger_perturbation('MTA_Pelvis_Root',[+pm if st=='R' else-pm,0.0,0.0],delay_s=0.35,duration_s=0.6,tag='p2b_pelvis')
    ctx['pulse_triggered']=True
   hhr=clamp(t_hrx-1.15*(t_clr-ef.ego_clr_sw),t_hrx-0.06,t_hrx+0.08)if t_hrx<-0.5 else t_hrx
   (ar,ary)=level_ankle_targets(q,sw,ef.prx,ef.pry,pitch_offset=-0.018)
   cmd.update({f'hip_{sw}_rx':26.5*sw_sc*math.sin(clamp(hhr,-1.2,0.52))+115.0*sw_sc*(hhr-q[f'hip_{sw}_rx'])-12.5*qd[f'hip_{sw}_rx'],f'hip_{sw}_ry':0.55*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=ov_c)+95.0*sw_sc*(q[f'hip_{st}_ry']+ry_off-q[f'hip_{sw}_ry'])-8.5*qd[f'hip_{sw}_ry'],f'hip_{sw}_rz':-30.0*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz'],f'ankle_{sw}_rx':5.5*(ar-q[f'ankle_{sw}_rx'])-0.7*qd[f'ankle_{sw}_rx'],f'ankle_{sw}_ry':5.5*(ary-q[f'ankle_{sw}_ry'])-0.7*qd[f'ankle_{sw}_ry'],f'ankle_{sw}_rz':-4.5*q[f'ankle_{sw}_rz']-0.5*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-3.5*q[f'mtp_{sw}_rx']-0.4*qd[f'mtp_{sw}_rx']})
   relaxed=['arms_L_R_0Nm',f'knee_{sw}_0Nm_pendulum']
   sp=ctx['audit'][f'{sw_w}_shank_pendulum_span_rad']
   (sp[0],sp[1])=(min(sp[0],q[f'knee_{sw}_rx']),max(sp[1],q[f'knee_{sw}_rx']))
   ctx['audit'][f'{sw_w}_pulse_com_excursion_m']=max(ctx['audit'][f'{sw_w}_pulse_com_excursion_m'],abs(ef.cx_st-ctx['audit'][f'hold_ref_cx_{st}']))
   if ef.fn_sw==0.0 and(t_clr-0.03<=ef.ego_clr_sw<=t_clr+0.02 if t_hrx<-0.5 else ef.ego_clr_sw>=0.04):
    ctx['hold_valid_s']+=dt
  ex=fuse_unipedal_pillar_and_spine(cmd,organism,ef,ctx,spine_servo,pillar_servo,xg,yg,pry_r)
  h_req=float(p['hold_duration_s'])
  done=ctx['subphase']=='hold' and ctx['hold_valid_s']>=h_req and(ctx['t_phase']>=h_req+0.2)and(abs(ef.vx_st)<0.028)and(abs(ex)<0.012)
  if done:
   ctx['audit'][f'{sw_w}_hold_2s_in_15_20cm']=True
  return(cmd,(0.0,ef.w_tot)if st=='R' else(ef.w_tot,0.0),relaxed,ph_lbl,done)
class Atom_BlindFootprintReturn(ReadOnlySubconsciousBlock):
 (CLASS_ID,INHERITANCE_LAYER,MOTION_MATURITY)=('Atom_BlindFootprintReturn','Human','invariante_multi_move')
 DEFAULT_PARAMS={'stance_side':'R','hover_fold_rad':0.265,'target_dx_offset_m':0.0,'target_dy_offset_m':0.0,'first_touch_gate_n':16.0,'return_duration_s':2.15}
 DOF_SIGNATURE=('swing_feeler_to_pillar_8dof','stance_bumpless_handover_8dof')
 def start(self,ctx:dict,q_now:dict):
  (ctx['subphase'],ctx['t_phase'],ctx['hover_ready'],ctx['t_desc_start'])=('descent',0.0,False,0.0)
  (ctx['al_desc'],ctx['al_feeler'],ctx['pry_sink'])=(float(self._params['hover_fold_rad']),0.02,0.0)
  (ctx['dy_trim'],ctx['dx_trim'],ctx['trim_frozen'],ctx['snap_q'])=(0.0,0.0,False,dict(q_now))
 def step(self,organism,timeline,ctx:dict,spine_servo:Servo_PlumbedSpineAndNeck,pillar_servo:Servo_UnipedalSphericalPillar):
  (p,ef)=(self._params,read_unipedal_ego_frame(organism,ctx,self._params['stance_side']))
  (st,sw,q,qd,dt,w_tot,sw_sc)=(ef.st,ef.sw,ef.q,ef.qd,ef.dt,ef.w_tot,ef.scale_w)
  (sw_w,relaxed,cmd)=('left' if st=='R' else 'right',['arms_L_R_0Nm'],{})
  if ctx['subphase']=='descent':
   ph_lbl='P4a_hover_align_and_soft_first_touch_left' if st=='R' else 'P9a_hover_align_and_soft_first_touch_right'
   yg=-0.048+0.005*cos_ramp(min(1.0,ctx['t_phase']/1.25))
   if not ctx['hover_ready']:
    (xg,pry_r)=(ef.st_sign*0.002,ef.st_sign*(0.024+0.004*cos_ramp(ctx['t_phase']/0.6)))
   else:
    sdp=cos_ramp(min(1.0,(ctx['t_phase']-ctx['t_desc_start'])/1.15))
    xg=ef.st_sign*0.002*(1.0-sdp)-ef.st_sign*0.008*sdp
    if ctx['al_desc']<0.07 and ef.fn_sw<19.0*sw_sc:
     ctx['pry_sink']=min(0.022,ctx['pry_sink']+0.026*dt)
    elif ef.fn_sw>24.0*sw_sc:
     ctx['pry_sink']=max(0.0,ctx['pry_sink']-0.03*dt)
    pry_r=ef.st_sign*(0.028*(1.0-sdp))-ef.st_sign*ctx['pry_sink']
   exp_s=(0.0,w_tot)if st=='R' else(w_tot,0.0)
   p0b=ctx.get('p0_baseline')or{}
   (dx0_r,dy0_r)=(float(p0b.get('dx_lr0',ctx['dx_lr0'])),float(p0b.get('dy_lr0',ctx['dy_lr0'])))
   (edy,edx)=(ef.prop.left_rel_right_xy_m[1]-(dy0_r+float(p['target_dy_offset_m'])),ef.prop.left_rel_right_xy_m[0]-(dx0_r+float(p['target_dx_offset_m'])))
   (dy_sw,dx_sw)=(edy if sw=='L' else-edy,-edx if sw=='L' else+edx)
   if ef.fn_sw<FREE_AIR_SPRING_GATE_SOLE_N and(not ctx['trim_frozen']):
    sa=cos_ramp((ctx['t_phase']-0.85)/0.35)if ctx['t_phase']>0.85 else 0.0
    (ctx['dy_trim'],ctx['dx_trim'])=(clamp(ctx['dy_trim']-sa*2.2*dy_sw*dt,-0.045,0.045),clamp(ctx['dx_trim']-sa*2.0*dx_sw*dt,-0.04,0.04))
   elif ctx['hover_ready']and ef.fn_sw>=FREE_AIR_SPRING_GATE_SOLE_N:
    ctx['trim_frozen']=True
   (kb_sw,hf)=(max(ef.k0_sw,0.005),float(p['hover_fold_rad']))
   (afrx,afry)=level_ankle_targets(q,sw,ef.prx,ef.pry)
   if not ctx['hover_ready']:
    if ef.fn_sw>0.1:
     ctx['audit'][f'{sw_w}_hover_align_graze']=True
    s1=cos_ramp(ctx['t_phase']/1.2)
    hr=ctx['snap_q'][f'hip_{sw}_rx']+s1*(q[f'hip_{st}_rx']-hf+ctx['dy_trim']-ctx['snap_q'][f'hip_{sw}_rx'])
    kr=ctx['snap_q'][f'knee_{sw}_rx']+s1*(kb_sw+2.0*hf-ctx['snap_q'][f'knee_{sw}_rx'])
    ar=(1.0-s1)*ctx['snap_q'][f'ankle_{sw}_rx']+s1*afrx
    cmd.update({f'hip_{sw}_rx':26.5*sw_sc*math.sin(clamp(hr,-1.1,0.0))+120.0*sw_sc*(hr-q[f'hip_{sw}_rx'])-12.0*qd[f'hip_{sw}_rx'],f'knee_{sw}_rx':(55.0+75.0*s1)*sw_sc*(kr-q[f'knee_{sw}_rx'])-(6.0+6.5*s1)*qd[f'knee_{sw}_rx'],f'ankle_{sw}_rx':26.0*(ar-q[f'ankle_{sw}_rx'])-2.8*qd[f'ankle_{sw}_rx'],f'hip_{sw}_ry':(0.55+0.45*s1)*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=0.31)+115.0*sw_sc*(q[f'hip_{st}_ry']+ctx['dx_trim']-q[f'hip_{sw}_ry'])-9.5*qd[f'hip_{sw}_ry'],f'ankle_{sw}_ry':24.0*(afry-q[f'ankle_{sw}_ry'])-2.4*qd[f'ankle_{sw}_ry'],f'hip_{sw}_rz':-30.0*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz'],f'ankle_{sw}_rz':-20.0*q[f'ankle_{sw}_rz']-2.0*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-18.0*q[f'mtp_{sw}_rx']-1.8*qd[f'mtp_{sw}_rx']})
    if ctx['t_phase']>=1.22 and ef.ego_clr_sw>=0.024 and(abs(qd[f'knee_{sw}_rx'])<0.18):
     (ctx['hover_ready'],ctx['t_desc_start'],ctx['al_desc'])=(True,ctx['t_phase'],hf)
   else:
    ctx['al_desc']=max(0.0,ctx['al_desc']-0.21*dt)if ef.fn_sw<20.0*sw_sc else clamp(ctx['al_desc']+0.001*(ef.fn_sw-22.0*sw_sc)*dt,0.0,0.16)
    (ald,fsw)=(ctx['al_desc'],clamp(1.0-ef.fn_sw/(35.0*sw_sc),0.0,1.0))
    (hr,kr)=(q[f'hip_{st}_rx']-ald+ctx['dy_trim'],kb_sw+2.0*ald)
    cmd.update({f'hip_{sw}_rx':26.5*sw_sc*math.sin(clamp(hr,-0.5,0.0))+110.0*sw_sc*(hr-q[f'hip_{sw}_rx'])-11.0*qd[f'hip_{sw}_rx'],f'knee_{sw}_rx':105.0*sw_sc*(kr-q[f'knee_{sw}_rx'])-11.0*qd[f'knee_{sw}_rx'],f'ankle_{sw}_rx':24.0*(afrx-q[f'ankle_{sw}_rx'])-2.6*qd[f'ankle_{sw}_rx'],f'hip_{sw}_ry':fsw*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=0.31)+(55.0+60.0*fsw)*sw_sc*(q[f'hip_{st}_ry']+ctx['dx_trim']-q[f'hip_{sw}_ry'])-9.0*qd[f'hip_{sw}_ry'],f'ankle_{sw}_ry':22.0*(afry-q[f'ankle_{sw}_ry'])-2.2*qd[f'ankle_{sw}_ry'],f'hip_{sw}_rz':-26.0*fsw*q[f'hip_{sw}_rz']-3.5*qd[f'hip_{sw}_rz'],f'ankle_{sw}_rz':-20.0*q[f'ankle_{sw}_rz']-2.2*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':-18.0*q[f'mtp_{sw}_rx']-1.8*qd[f'mtp_{sw}_rx']})
    cf=min(ef.fn_sw,28.0*sw_sc)
    exp_s=(cf,w_tot-cf)if st=='R' else(w_tot-cf,cf)
   fuse_unipedal_pillar_and_spine(cmd,organism,ef,ctx,spine_servo,pillar_servo,xg,yg,pry_r)
   if ctx['hover_ready']and(ef.fn_sw>=float(p['first_touch_gate_n'])*sw_sc and ctx['t_phase']-ctx['t_desc_start']>=0.35 or ctx['t_phase']>=4.2):
    ctx['trim_frozen']=True
    ctx['audit'][f'{sw_w}_touch_dy_mm']=(ef.prop.left_rel_right_xy_m[1]-dy0_r)*(1000.0 if st=='R' else-1000.0)
    (ctx['audit'][f'{sw_w}_touch_dx_err_mm'],ctx['audit'][f'{sw_w}_touch_fn_n'])=((ef.prop.left_rel_right_xy_m[0]-dx0_r)*1000.0,ef.fn_sw)
    (ctx['al_feeler'],ctx['subphase'],ctx['t_phase'],ctx['bfr_desc_cmd'])=(max(0.0,ctx['al_desc']),'return',0.0,dict(cmd))
    ctx['snap_q']=dict(q,cx_mid0=ef.bal.com_rel_midfoot_xy[0],pry_touch=ef.pry,dy_trim_touch=ctx['dy_trim'],dx_trim_touch=ctx['dx_trim'])
   if ctx['hover_ready']and ef.fn_sw<float(p['first_touch_gate_n'])*sw_sc and(ef.fn_st>=0.85*w_tot):
    relaxed=[f'leg_{sw}_tactile_feeler']+list(relaxed)
   return(cmd,exp_s,relaxed,ph_lbl,False)
  (ph_lbl,T_ret)=('P4b_bumpless_com_driven_return_from_right' if st=='R' else 'P9c_bumpless_com_driven_return_from_left',float(p['return_duration_s']))
  (cx_m,cy_m)=ef.bal.com_rel_midfoot_xy
  (vx_m,vy_m)=ctx['vel_rel']['mid']
  cx_m0=ctx['snap_q']['cx_mid0']
  (xr,vr,ar)=min_jerk(ctx['t_phase'],T_ret,cx_m0,0.0)
  s_com=clamp(1.0-cx_m/(cx_m0 if abs(cx_m0)>0.02 else ef.st_sign*0.09),0.0,1.0)
  s_bi=clamp(ef.fn_sw/(14.0*sw_sc),0.0,1.0)*cos_ramp(clamp((s_com-0.12)/0.82,0.0,1.0))
  if s_com>0.45:
   dr=max(0.0,1.0-dt/0.22)
   for ik in _INT_KEYS:
    ctx[ik]*=dr
  (ex,ey)=(cx_m-xr,cy_m+0.043)
  xcop_m=xr-ar/ef.w0_sq+2.15*(ex+(vx_m-vr)/ef.w0)
  wL=clamp(0.5+xcop_m/ef.span_x,0.035,0.965)
  wR=1.0-wL
  (w_st_d,w_sw_d)=(wR,wL)if st=='R' else(wL,wR)
  (exp_s,tfn)=((w_tot*wL,w_tot*wR),max(ef.soles.total_n,250.0*sw_sc))
  trem=w_tot*(xcop_m-(ef.soles.left_n-ef.soles.right_n)/tfn*(0.5*ef.span_x))
  tax_tot=w_tot*-cy_m-480.0*sw_sc*ey-175.0*sw_sc*vy_m
  ctx['al_feeler']=clamp(ctx['al_feeler']+(0.0014*(ef.fn_sw-w_sw_d*w_tot)/sw_sc-0.14*s_com)*dt,0.0,0.16)if s_com<0.75 else max(0.0,ctx['al_feeler']-0.2*dt)
  (alf,wcs)=(ctx['al_feeler'],clamp(ef.fn_sw/(45.0*sw_sc),0.0,1.0))
  (lim_sw,lim_st)=(max(0.6*sw_sc,20.5*sw_sc*(ef.fn_sw/w_tot)),max(2.0*sw_sc,20.5*sw_sc*(ef.fn_st/w_tot)))
  (afrx,afry)=level_ankle_targets(q,sw,ef.prx,ef.pry)
  (tax_sw,tax_st)=(w_sw_d*tax_tot-(18.0*w_sw_d+4.0)*qd[f'ankle_{sw}_rx'],w_st_d*tax_tot-(18.0*w_st_d+6.0)*qd[f'ankle_{st}_rx'])
  (dy_tt,dx_tt)=(ctx['snap_q'].get('dy_trim_touch',0.0),ctx['snap_q'].get('dx_trim_touch',0.0))
  (th_sw_u,th_sw_b)=(95.0*sw_sc*(q[f'hip_{st}_rx']-alf+dy_tt-q[f'hip_{sw}_rx'])-9.5*qd[f'hip_{sw}_rx'],w_sw_d*ef.m_hat*9.81*-ef.hy+155.0*sw_sc*ef.prx_err+28.0*ef.pw[0]-6.0*qd[f'hip_{sw}_rx'])
  (t_cpl,fsw_r)=(0.5*ef.span_x*w_tot*(wR-wL),clamp(1.0-ef.fn_sw/(40.0*sw_sc),0.0,1.0))
  try_sw_u=fsw_r*pillar_servo.swing_leg_frontal_overhang_ff(ef.pry,q[f'hip_{sw}_ry'],w_leg=ef.w_leg,coeff=0.31)+55.0*sw_sc*(q[f'hip_{st}_ry']+dx_tt-q[f'hip_{sw}_ry'])-8.0*qd[f'hip_{sw}_ry']
  try_sw_b=w_sw_d*(t_cpl+ef.m_hat*9.81*ef.hx)+185.0*sw_sc*ef.pry+32.0*ef.pw[1]-6.5*qd[f'hip_{sw}_ry']
  asw_rx=s_bi*tax_sw+(1.0-s_bi)*(20.0*(afrx-q[f'ankle_{sw}_rx'])-2.5*qd[f'ankle_{sw}_rx'])
  hsw_rx=(1.0-s_bi)*th_sw_u+s_bi*th_sw_b
  sbr=pillar_servo.signed_sagittal_pelvic_brace(q[f'hip_{sw}_rx'],hsw_rx,w_tot=w_tot)
  (th_st_u,th_st_b)=(ef.m_hat*9.81*-ef.hy+sbr+210.0*sw_sc*ef.prx_err+95.0*sw_sc*ctx['int_prx']+30.0*ef.pw[0]-6.5*qd[f'hip_{st}_rx'],w_st_d*ef.m_hat*9.81*-ef.hy+155.0*sw_sc*ef.prx_err+28.0*ef.pw[0]-6.0*qd[f'hip_{st}_rx'])
  pry_rr=(1.0-s_bi)*ctx['snap_q']['pry_touch']
  try_st_u=-ef.st_sign*(55.9*sw_sc)-try_sw_u+230.0*sw_sc*(ef.pry-pry_rr)+65.0*sw_sc*ctx['int_pry']+36.0*ef.pw[1]-6.5*qd[f'hip_{st}_ry']
  try_st_b=w_st_d*(t_cpl+ef.m_hat*9.81*ef.hx)+185.0*sw_sc*ef.pry+32.0*ef.pw[1]-6.5*qd[f'hip_{st}_ry']
  (trz_st_u,trz_st_b)=(-90.0*(q[f'hip_{st}_rz']-ctx['tare_hip_rz'][st])-28.0*ctx['int_rz']+18.0*ef.pw[2]-7.5*qd[f'hip_{st}_rz'],-14.0*w_st_d*q[f'hip_{st}_rz']+16.0*ef.pw[2]-6.5*qd[f'hip_{st}_rz'])
  cmd.update({f'ankle_{sw}_rx':asw_rx,f'ankle_{sw}_ry':s_bi*wcs*lim_sw*math.tanh(trem*(ef.fn_sw/tfn)/max(lim_sw,0.0001))+(1.0-s_bi*wcs)*(18.0*(afry-q[f'ankle_{sw}_ry']))-(12.0*s_bi+2.2)*qd[f'ankle_{sw}_ry'],f'ankle_{sw}_rz':-(45.0*s_bi+16.0*(1.0-s_bi))*q[f'ankle_{sw}_rz']-4.5*qd[f'ankle_{sw}_rz'],f'mtp_{sw}_rx':0.045*max(0.0,(asw_rx+1.5*sw_sc)/0.145)*s_bi-(20.0+25.0*s_bi)*q[f'mtp_{sw}_rx']-2.5*qd[f'mtp_{sw}_rx'],f'knee_{sw}_rx':(62.0+285.0*s_bi)*sw_sc*(max(ef.k0_sw,0.006)+2.0*alf-q[f'knee_{sw}_rx'])-(8.0+26.0*s_bi)*qd[f'knee_{sw}_rx'],f'hip_{sw}_rx':hsw_rx,f'hip_{sw}_ry':(1.0-s_bi)*try_sw_u+s_bi*try_sw_b,f'hip_{sw}_rz':-18.0*(1.0-s_bi)*q[f'hip_{sw}_rz']+16.0*s_bi*ef.pw[2]-5.5*qd[f'hip_{sw}_rz'],f'ankle_{st}_rx':tax_st,f'ankle_{st}_ry':lim_st*math.tanh(trem*(ef.fn_st/tfn)/max(lim_st,0.0001))-16.0*qd[f'ankle_{st}_ry'],f'ankle_{st}_rz':-58.0*q[f'ankle_{st}_rz']-6.0*qd[f'ankle_{st}_rz'],f'mtp_{st}_rx':0.048*max(0.0,(tax_st+2.0*sw_sc)/0.145)-45.0*q[f'mtp_{st}_rx']-3.5*qd[f'mtp_{st}_rx'],f'knee_{st}_rx':(380.0*(1.0-s_bi)+345.0*s_bi)*sw_sc*(max(ef.k0_st,0.015)-q[f'knee_{st}_rx'])-36.0*qd[f'knee_{st}_rx'],f'hip_{st}_rx':(1.0-s_bi)*th_st_u+s_bi*th_st_b,f'hip_{st}_ry':(1.0-s_bi)*try_st_u+s_bi*try_st_b,f'hip_{st}_rz':(1.0-s_bi)*trz_st_u+s_bi*trz_st_b})
  cmd.update(spine_servo.compute(organism,ef.bal,q,qd,ex,ctx['spine_rz_keys']))
  if ctx['t_phase']<0.14 and ctx.get('footwear_mode','barefoot')!='flat_shoe' and isinstance(ctx.get('bfr_desc_cmd'),dict):
   s_xf=cos_ramp(ctx['t_phase']/0.14)
   for(kb,vb)in ctx['bfr_desc_cmd'].items():
    if kb in cmd:
     cmd[kb]=(1.0-s_xf)*float(vb)+s_xf*cmd[kb]
  done=ctx['t_phase']>=T_ret and abs(ef.soles.left_n-ef.soles.right_n)<=22.0*sw_sc and(abs(cx_m)<=0.013)and(abs(vx_m)<=0.025)
  return(cmd,exp_s,relaxed,ph_lbl,done)
_LAZY_SISTER_EXPORTS={'Atom_UnipedalAnteriorStepProbe':'subconscious_probe_atoms','summarize_step_probe_audit':'subconscious_probe_atoms','Atom_BarefootAnteriorStepOpen':'subconscious_locomotion_atoms','Atom_BipedalStepAdvance':'subconscious_locomotion_atoms','Atom_UnipedalPosteriorLungeHeelOff':'subconscious_locomotion_atoms','summarize_lunge_heel_off_audit':'subconscious_locomotion_atoms','summarize_step_advance_audit':'subconscious_locomotion_atoms','summarize_step_open_audit':'subconscious_locomotion_atoms','Atom_BilateralBarefootSquat':'subconscious_squat_atoms','summarize_squat_audit':'subconscious_squat_atoms','Atom_BilateralPlantarClutchSquat':'subconscious_clutch_atoms','summarize_plantar_clutch_squat_audit':'subconscious_clutch_atoms','Servo_SubconsciousReversibilityAppraisal':'subconscious_reversibility','summarize_reversibility_audit':'subconscious_reversibility','resolve_courage_checkpoint_dwell_s':'subconscious_reversibility'}
def __getattr__(name:str):
 mod_name=_LAZY_SISTER_EXPORTS.get(name)
 if mod_name is not None:
  import importlib
  val=getattr(importlib.import_module(mod_name),name)
  globals()[name]=val
  return val
 raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
def __dir__():
 return sorted(set(globals())|set(_LAZY_SISTER_EXPORTS))
