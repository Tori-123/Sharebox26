#!/usr/bin/env python3
"""Sharebox26 review design. Standard-library generator; not a fabrication release."""
import json, math, re, uuid, csv, collections
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'sharebox26-eda-v01/'+s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
def p(n,x,y,w,h,drill=0): return dict(n=str(n),x=x,y=y,w=w,h=h,drill=drill)
def dual(n,pitch,span,pw,ph):
    return [p(i+1,-span/2,(i-(n/2-1)/2)*pitch,pw,ph) for i in range(n//2)]+[p(n-i,span/2,(i-(n/2-1)/2)*pitch,pw,ph) for i in range(n//2)]
FPS={
 'TP_SMD':[p(1,0,0,2,2)],
 'R0805':[p(1,-.95,0,1.1,1.3),p(2,.95,0,1.1,1.3)],
 'C0805':[p(1,-.95,0,1.1,1.3),p(2,.95,0,1.1,1.3)],
 'C1210':[p(1,-1.4,0,1.4,2.8),p(2,1.4,0,1.4,2.8)],
 'C_RADIAL8_P3.5':[p(1,-1.75,0,1.8,1.8,.8),p(2,1.75,0,1.8,1.8,.8)],
 'R1206':[p(1,-1.5,0,1.5,1.8),p(2,1.5,0,1.5,1.8)],
 'SMA':[p(1,-2.1,0,2.5,2.3),p(2,2.1,0,2.5,2.3)],
 'SMB':[p(1,-2.4,0,2.5,2.5),p(2,2.4,0,2.5,2.5)],
 'SOD123':[p(1,-1.65,0,1.3,1.2),p(2,1.65,0,1.3,1.2)],
 'SOT23':[p(1,-1,-.95,1.2,.6),p(2,-1,.95,1.2,.6),p(3,1,0,1.2,.6)],
 'SOT23_6':[p(1,-1,-.95,1.2,.6),p(2,-1,0,1.2,.6),p(3,-1,.95,1.2,.6),p(4,1,.95,1.2,.6),p(5,1,0,1.2,.6),p(6,1,-.95,1.2,.6)],
 'SOIC8':dual(8,1.27,5.4,1.5,.6),
 'VSSOP8':dual(8,.5,2.9,1.0,.3),
 'TSSOP14':dual(14,.65,5.8,1.5,.4),
 'TSSOP16':dual(16,.65,5.8,1.5,.4),
 'HTSSOP28_EP':dual(28,.65,5.8,1.5,.45)+[p(29,0,0,2.94,5.62)],
 'SIP3':[p(i+1,(i-1)*2.54,0,1.8,1.8,1) for i in range(3)],
 'FUSE_5x20':[p(1,-11.25,0,4,4,1.4),p(2,11.25,0,4,4,1.4)],
 'HDR2':[p(i+1,(i-.5)*2.54,0,1.8,1.8,1) for i in range(2)],
 'HDR3':[p(i+1,(i-1)*2.54,0,1.8,1.8,1) for i in range(3)],
 'TERM2_5.08':[p(i+1,(i-.5)*5.08,0,3.2,3.2,1.3) for i in range(2)],
 'TERM3_5.08':[p(i+1,(i-1)*5.08,0,3.2,3.2,1.3) for i in range(3)],
 'SWD5':[p(i+1,(i-2)*2.54,0,1.8,1.8,1) for i in range(5)],
 'HDR8':[p(i+1,(i-3.5)*2.54,0,1.8,1.8,1) for i in range(8)],
 'HDR4':[p(i+1,(i-1.5)*2.54,0,1.8,1.8,1) for i in range(4)],
 'SW2':[p(1,-2,0,2,2,1),p(2,2,0,2,2,1)],
}
# LQFP64: pin1 top-left side; counter-clockwise numbering viewed from above.
FPS['LQFP64']=[p(i+1,-5.8,(i-7.5)*.5,1.5,.3) for i in range(16)]+[p(i+17,(i-7.5)*.5,5.8,.3,1.5) for i in range(16)]+[p(i+33,5.8,(7.5-i)*.5,1.5,.3) for i in range(16)]+[p(i+49,(7.5-i)*.5,-5.8,.3,1.5) for i in range(16)]
# Names used by the JLC SMT uploader. Geometry stays in FPS; these strings are only for the BOM.
JLC_FP={'R0805':'0805','C0805':'0805','C1210':'1210','SMA':'SMA','SMB':'SMB','SOD123':'SOD-123','SOT23':'SOT-23','SOT23_6':'SOT-23-6','SOIC8':'SOP-8','VSSOP8':'VSSOP-8','TSSOP14':'TSSOP-14','TSSOP16':'TSSOP-16','HTSSOP28_EP':'HTSSOP-28','LQFP64':'LQFP-64','TP_SMD':'测试点','C_RADIAL8_P3.5':'直插电解','SIP3':'SIP-3','FUSE_5x20':'保险丝座','HDR2':'HDR-1x2','HDR3':'HDR-1x3','HDR4':'HDR-1x4','HDR8':'HDR-1x8','SWD5':'HDR-1x5','TERM2_5.08':'端子-2P','TERM3_5.08':'端子-3P','SW2':'直插按键'}
def jlc_place(fp):
 if fp=='TP_SMD':return '不贴'
 return '插件不贴' if any(z['drill'] for z in FPS[fp]) else 'SMT贴片'
def jlc_comment(value):
 v=value.strip()
 if v.startswith('GREEN'):return '绿色LED'
 if v.startswith('CBI '):return v.split()[1].split('(')[0]
 m=re.match(r'^(\d+\.?\d*)([kKmMnNuUpR])(?:\s+(\d+(?:\.\d+)?)V)?(?:\s+(0\.1%|0\.5%|1%))?(?:\s+\S.*)?$',v)
 if m:
  num,u,volt,tol=m.groups()
  if u in 'kK':s=f'{num}kΩ'
  elif u=='R':s=f'{num}Ω'
  elif u=='M':s=f'{num}MΩ'
  else:
   s=f'{num}{"nF" if u=="n" else "uF" if u in "uU" else "pF" if u=="p" else "mF"}'
   if volt:s+=f' {volt}V'
  if tol:s+=f' ±{tol}'
  return s
 for tail in (' flyback',' ADC clamp',' input clamp'):
  if v.endswith(tail):return v[:-len(tail)]
 return v

class Design:
 def __init__(self,name,w,h): self.name=name;self.w=w;self.h=h;self.parts=[];self.counters=collections.Counter();self.notes=[]
 def add(self,ref,val,fp,x,y,pins,group,mpn='',names=None,rotation=0):
  pins={str(k):v for k,v in pins.items()}; assert set(pins)<=set(v['n'] for v in FPS[fp]),(ref,fp,pins)
  self.parts.append(dict(ref=ref,value=val,fp=fp,x=x,y=y,rotation=rotation,pins=pins,names=names or {},group=group,mpn=mpn or val));return ref
 def passive(self,prefix,val,a,b,x,y,group,fp=None):
  self.counters[prefix]+=1;r=f'{prefix}{self.counters[prefix]}'
  return self.add(r,val,fp or ('C1210' if prefix=='C' and val.startswith('10u 35V') else 'C0805' if prefix=='C' else 'R0805'),x,y,{'1':a,'2':b},group)
 def R(self,v,a,b,x,y,g,fp=None): return self.passive('R',v,a,b,x,y,g,fp)
 def C(self,v,a,b,x,y,g,fp=None): return self.passive('C',v,a,b,x,y,g,fp)
 def pads(self,c):
  for z in FPS[c['fp']]:
   z=z.copy(); t=math.radians(c['rotation']); xx=z['x']*math.cos(t)-z['y']*math.sin(t);yy=z['x']*math.sin(t)+z['y']*math.cos(t)
   z.update(ax=round(c['x']+xx,4),ay=round(c['y']+yy,4),net=c['pins'].get(z['n']));yield z
 def netmap(self):
  nm=collections.defaultdict(list)
  for c in self.parts:
   for n,net in c['pins'].items():
    if net: nm[net].append((c['ref'],n))
  return dict(sorted(nm.items()))

def common_bus(d,x,y,group='BUS'):
 d.add('U3','THVD1410D','SOIC8',x,y,{1:'UART_RX',2:'RS_DIR',3:'RS_DIR',4:'UART_TX',5:'GND',6:'BUS_A',7:'BUS_B',8:'+3V3'},group)
 d.C('100n 16V','+3V3','GND',x+6,y-5,group)
 d.R('10k','RS_DIR','GND',x-6,y-5,group)
 d.add('J2','BUS IN A B GND','HDR3',x-3,y-13,{1:'BUS_A',2:'BUS_B',3:'GND'},group)
 d.add('J3','BUS OUT A B GND','HDR3',x+10,y-13,{1:'BUS_A',2:'BUS_B',3:'GND'},group)
 d.R('120R 1%','BUS_A','TERM_B',x+9,y+6,group)
 d.add('JP1','TERM bridge: ends only','HDR2',x+9,y+11,{1:'TERM_B',2:'BUS_B'},group)
 # SM712 SOT23: 1=A,2=B,3=GND; review actual vendor pin numbering.
 d.add('D1','SM712','SOT23',x-7,y+8,{1:'BUS_A',2:'BUS_B',3:'GND'},group,names={'1':'LINE1','2':'LINE2','3':'GND'})

def node():
 d=Design('SB26_NODE8_DRAFT',180,130);g='01_POWER'
 d.add('J1','12V CTRL / GND / 12V LOCK','TERM3_5.08',17,116,{1:'CTRL_RAW',2:'GND',3:'LOCK_RAW'},g)
 d.add('F1','T500mA provisional','FUSE_5x20',19,100,{1:'CTRL_RAW',2:'CTRL_FUSED'},g)
 d.add('F2','T3.15A provisional','FUSE_5x20',19,87,{1:'LOCK_RAW',2:'LOCK_FUSED'},g)
 d.add('D2','STPS1L40A','SMA',34,102,{1:'CTRL_12',2:'CTRL_FUSED'},g,names={'1':'K','2':'A'})
 d.add('D3','CBI SS54(SMB)','SMB',34,87,{1:'LOCK_12',2:'LOCK_FUSED'},g,names={'1':'K','2':'A'})
 d.add('D4','SMBJ15A','SMB',43,96,{1:'LOCK_12',2:'GND'},g,names={'1':'K','2':'A'})
 d.add('U2','R-78E3.3-0.5','SIP3',19,72,{1:'CTRL_12',2:'GND',3:'+3V3'},g)
 d.C('10u 35V','CTRL_12','GND',14,65,g);d.C('10u 10V','+3V3','GND',24,65,g);d.C('100n 16V','+3V3','GND',24,61,g)
 d.C('47u 35V','LOCK_12','GND',44,88,g,'C_RADIAL8_P3.5');d.C('100n 50V','LOCK_12','GND',44,84,g)
 # Independent high-side cutoff, default gate pulled to source.
 d.add('Q1','AO4407A','SOIC8',55,88,{1:'LOCK_12',2:'LOCK_12',3:'LOCK_12',4:'POWER_GATE',5:'LOCK_VS',6:'LOCK_VS',7:'LOCK_VS',8:'LOCK_VS'},g)
 d.R('100k','POWER_GATE','LOCK_12',55,96,g);d.R('10k','POWER_GATE','GATE_SINK',55,100,g)
 d.add('Q2','2N7002','SOT23',63,98,{1:'ACTUATE',2:'GND',3:'GATE_SINK'},g)
 d.R('100k','ACTUATE','GND',64,104,g)
 d.add('D5','BZT52C10','SOD123',62,88,{1:'LOCK_12',2:'POWER_GATE'},g,names={'1':'K','2':'A'})
 d.R('10k 1%','LOCK_12','VIN_ADC',39,70,g);d.R('2.2k 1%','VIN_ADC','GND',39,74,g);d.C('100n','VIN_ADC','GND',39,78,g)
 d.add('D50','BAT54S ADC clamp','SOT23',44,60,{1:'GND',2:'+3V3',3:'VIN_ADC'},g)
 d.add('D51','BAT54S ADC clamp','SOT23',49,60,{1:'GND',2:'+3V3',3:'VS_ADC'},g)
 d.R('10k 1%','LOCK_VS','VS_ADC',49,70,g);d.R('2.2k 1%','VS_ADC','GND',49,74,g);d.C('100n','VS_ADC','GND',49,78,g)
 g='02_MCU'
 phys=['PC11','PC12','PC13','PC14','PC15','VBAT','VREF','VDD','VSS','PF0','PF1','NRST','PC0','PC1','PC2','PC3','PA0','PA1','PA2','PA3','PA4','PA5','PA6','PA7','PC4','PC5','PB0','PB1','PB2','PB10','PB11','PB12','PB13','PB14','PB15','PA8','PA9','PC6','PC7','PD8','PD9','PA10','PA11','PA12','PA13','PA14','PA15','PC8','PC9','PD0','PD1','PD2','PD3','PD4','PD5','PD6','PB3','PB4','PB5','PB6','PB7','PB8','PB9','PC10']
 alloc={'VBAT':'+3V3','VREF':'+3V3','VDD':'+3V3','VSS':'GND','NRST':'RESET_N',
 'PB0':'SEL0','PB1':'SEL1','PB2':'SEL2','PB3':'REQUEST_HOLD',
 'PA0':'CURRENT1','PA1':'CURRENT2','PA2':'VIN_ADC','PA3':'FAULT1_N','PA4':'FAULT2_N','PA5':'PULSE_TRIG','PA6':'SAFE_GRANT','PA7':'ACTUATE',
 'PB8':'DIAG1_L','PB9':'DIAG1_H','PB10':'DIAG2_L','PB11':'DIAG2_H','PA8':'RS_DIR','PA9':'UART_TX','PA10':'UART_RX',
 'PC0':'ID0','PC1':'ID1','PC2':'HEARTBEAT','PC4':'VS_ADC','PA13':'SWDIO','PA14':'SWCLK'}
 for i,port in enumerate(['PC6','PC7','PC8','PC9','PC10','PC11','PC12','PD0']): alloc[port]=f'DOOR{i+1}'
 for i,port in enumerate(['PD1','PD2','PD3','PD4','PD5','PD6','PD8','PD9']): alloc[port]=f'LATCH{i+1}'
 d.add('U1','STM32G071RBT7','LQFP64',97,65,{i+1:alloc.get(n) for i,n in enumerate(phys)},g,names={str(i+1):n for i,n in enumerate(phys)})
 d.C('100n','+3V3','GND',89,59,g);d.C('4.7u 10V','+3V3','GND',87,55,g);d.C('100n VREF','+3V3','GND',87,63,g)
 d.R('10k','RESET_N','+3V3',82,59,g);d.C('100n','RESET_N','GND',82,63,g)
 d.add('SW1','RESET momentary','SW2',79,52,{1:'RESET_N',2:'GND'},g)
 d.add('J4','SWD 3V3 IO CLK GND RESET','SWD5',100,46,{1:'+3V3',2:'SWDIO',3:'SWCLK',4:'GND',5:'RESET_N'},g)
 for i in range(2):
  d.add(f'SW{i+2}',f'ID{i} strap','HDR2',113+i*8,47,{1:f'ID{i}',2:'GND'},g);d.R('10k',f'ID{i}','+3V3',113+i*8,52,g)
 d.add('D6','GREEN internal','C0805',103,53,{1:'GND',2:'LED_A'},g,names={'1':'K','2':'A'});d.R('1k','HEARTBEAT','LED_A',102,57,g)
 # Pull SWCLK/BOOT0 down, boot option nBOOT_SEL must be programmed/documented.
 d.R('100k','SWCLK','GND',107,45,g)
 common_bus(d,23,48)
 g='03_INTERLOCK'
 d.add('J5','GRANT / GND','HDR2',154,88,{1:'GRANT_EXT',2:'GND'},g)
 d.R('1k','GRANT_EXT','GRANT_FILTER',148,82,g);d.R('10k','GRANT_FILTER','GND',148,78,g);d.C('10n','GRANT_FILTER','GND',148,74,g)
 # SN74LVC1G17 DBV:1NC2A3GND4Y5VCC; use 6-pin Schmitt instead? 74HC14 TSSOP14 well known, spare inputs tied low.
 d.add('U10','SN74HC14PW','TSSOP14',156,63,{1:'GRANT_FILTER',2:'GRANT_INV',3:'GRANT_INV',4:'GRANT',5:'GND',6:None,7:'GND',8:None,9:'GND',10:None,11:'GND',12:None,13:'GND',14:'+3V3'},g)
 d.C('100n','+3V3','GND',160,56,g)
 d.add('U9','TPS3808G33DBVR','SOT23_6',136,49,{1:'RESET_N',2:'GND',3:'MR_N',4:None,5:'+3V3',6:'+3V3'},g,names={'1':'RESET_N','2':'GND','3':'MR_N','4':'CT_NC','5':'SENSE','6':'VDD'})
 d.R('10k','MR_N','+3V3',136,43,g);d.C('100n','+3V3','GND',142,49,g)
 # AND gate pinout: A1 B1 Y1 A2 B2 Y2 GND Y3 A3 B3 Y4 A4 B4 VCC
 d.add('U8','SN74HC08PW','TSSOP14',138,62,{1:'GRANT',2:'RESET_N',3:'SAFE_GRANT',4:'SAFE_GRANT',5:'TIMEOUT_Q',6:'WINDOW',7:'GND',8:'ACTUATE',9:'WINDOW',10:'REQUEST_HOLD',11:None,12:'GND',13:'GND',14:'+3V3'},g)
 d.add('U7','SN74LVC1G74DCUR','VSSOP8',125,62,{1:'PULSE_TRIG',2:'+3V3',3:None,4:'GND',5:'ONCE_Q',6:'SAFE_GRANT',7:'+3V3',8:'+3V3'},g)
 d.add('U6','LTC6993IS6-1#TRMPBF','SOT23_6',125,75,{1:'ONCE_Q',2:'GND',3:'TIMER_SET',4:'TIMER_DIV',5:'+3V3',6:'TIMEOUT_Q'},g)
 d.R('191k 0.5%','TIMER_SET','GND',120,82,g)
 d.R('90.9k 1%','+3V3','TIMER_DIV',128,82,g);d.R('62k 1%','TIMER_DIV','GND',128,86,g)
 d.R('100k','PULSE_TRIG','GND',119,67,g);d.R('100k','REQUEST_HOLD','GND',120,57,g)
 for x,y in [(130,57),(132,68),(119,74)]:d.C('100n','+3V3','GND',x,y,g)
 d.add('U11','CD74HC238PW','TSSOP16',94,83,{1:'SEL0',2:'SEL1',3:'SEL2',4:'GND',5:'GND',6:'ACTUATE',7:'DEC8',8:'GND',9:'DEC7',10:'DEC6',11:'DEC5',12:'DEC4',13:'DEC3',14:'DEC2',15:'DEC1',16:'+3V3'},g)
 d.C('100n','+3V3','GND',94,91,g)
 for i in range(3):d.R('100k',f'SEL{i}','GND',87+i*5,95,g)
 # Drivers and 8 lock headers, diagnostic and ADC filters.
 for k in range(2):
  g=f'0{4+k}_DRIVER{k+1}'; x=76+k*42;y=105;offs=k*4
  pins={1:'GND',2:None,3:f'IN{offs+1}',4:f'IN{offs+2}',5:f'IN{offs+3}',6:f'IN{offs+4}',7:f'DIAG{k+1}_H',8:f'DIAG{k+1}_L',9:f'FAULT{k+1}_N',10:f'CS{k+1}',11:f'CL{k+1}',12:'GND',13:'DIAG_HIGH',14:'DIAG_HIGH',15:f'LOCK{offs+4}',16:f'LOCK{offs+4}',17:f'LOCK{offs+3}',18:f'LOCK{offs+3}',19:None,20:'LOCK_VS',21:'LOCK_VS',22:'LOCK_VS',23:'LOCK_VS',24:None,25:f'LOCK{offs+2}',26:f'LOCK{offs+2}',27:f'LOCK{offs+1}',28:f'LOCK{offs+1}',29:'GND'}
  # Separate DIAG high resistors prevent inadvertently linking a switched supply with logic.
  pins[13]=f'DIAG_HIGH{k+1}';pins[14]=f'DIAG_HIGH{k+1}'
  d.add(f'U{4+k}','TPS4H160BQPWPRQ1','HTSSOP28_EP',x,y,pins,g)
  d.R('1k','+3V3',f'DIAG_HIGH{k+1}',x+7,y-8,g)
  d.C('100n 50V','LOCK_VS','GND',x+7,y-3,g);d.C('10u 35V','LOCK_VS','GND',x+7,y+1,g)
  d.R('787R 1% 2.54A',f'CL{k+1}','GND',x-7,y+4,g)
  d.R('300R 1%',f'CS{k+1}','GND',x-7,y+8,g)
  d.R('10k',f'CS{k+1}',f'CURRENT{k+1}',x-7,y+12,g);d.C('10n',f'CURRENT{k+1}','GND',x-7,y+16,g)
  d.add(f'D{7+k}','BAT54S ADC clamp','SOT23',x+7,y+10,{1:'GND',2:'+3V3',3:f'CURRENT{k+1}'},g,names={'1':'A1','2':'K2','3':'K1_A2'})
  d.R('10k',f'FAULT{k+1}_N','+3V3',x+7,y+15,g)
  for i in range(4):
   n=offs+i+1;xx=52+(n-1)*16
   d.R('1k',f'DEC{n}',f'IN{n}',x-9+(i%2)*6,y-14-(i//2)*4,g)
   d.add(f'JL{n:02}','LOCK + / GND','TERM2_5.08',xx,123,{1:f'LOCK{n}',2:'GND'},g)
   d.add(f'D{10+n}','SS34 flyback','SMA',xx,116,{1:f'LOCK{n}',2:'GND'},g,names={'1':'K','2':'A'})
 # Door and latch inputs: dedicated 2-pin dry-contact + pullup/series/RC/clamp.
 for bank in range(2):
  for i in range(8):
   n=i+1;sig=('DOOR' if bank==0 else 'LATCH')+str(n);raw=sig+'_RAW';xx=12+i*21; yy=10+bank*24;g=f'0{6+bank}_'+('DOORS' if bank==0 else 'LATCHES')
   d.add(('JD' if bank==0 else 'JS')+f'{n:02}',f'{sig} dry contact','HDR2',xx,yy,{1:raw,2:'GND'},g)
   d.R('10k',raw,'+3V3',xx,yy+5,g)
   d.R('4.7k',raw,sig,xx,yy+9,g);d.C('100n',sig,'GND',xx,yy+13,g)
   # BAV99 dual series: pin1=A1, pin2=K2, pin3=K1/A2.
   d.add(f'D{30+bank*8+i}','BAT54S input clamp','SOT23',xx+5,yy+9,{1:'GND',2:'+3V3',3:sig},g)
 for i,(net,x,y) in enumerate([('GND',6,69),('+3V3',30,69),('CTRL_12',6,75),('LOCK_VS',65,80),('ACTUATE',143,91),('SAFE_GRANT',143,95)],1):
  d.add(f'TP{i}',net,'TP_SMD',x,y,{1:net},'01_POWER' if i<5 else '03_INTERLOCK')
 d.alloc=alloc;return d

def master():
 d=Design('SB26_MASTER_IF_DRAFT',80,65);g='MASTER_INTERFACE'
 # Cable header only; ESP module remains separately mounted with external antenna.
 d.add('J1','ESP 3V3 GND TX RX DIR S0 S1 EN','HDR8',26,10,{1:'+3V3',2:'GND',3:'UART_TX',4:'UART_RX',5:'RS_DIR',6:'NSEL0',7:'NSEL1',8:'GRANT_ENABLE'},g)
 common_bus(d,22,36,g)
 d.add('U1','CD74HC238PW','TSSOP16',58,30,{1:'NSEL0',2:'NSEL1',3:'GND',4:'GND',5:'GND',6:'GRANT_ENABLE',7:None,8:'GND',9:None,10:None,11:None,12:'GRANT4',13:'GRANT3',14:'GRANT2',15:'GRANT1',16:'+3V3'},g)
 d.C('100n','+3V3','GND',64,23,g)
 for i,net in enumerate(['NSEL0','NSEL1','GRANT_ENABLE']):d.R('10k',net,'GND',50+i*8,42,g)
 for i in range(4):
  x=15+i*16;d.add(f'JG{i+1}',f'NODE{i+1} GRANT GND','HDR2',x,58,{1:f'GRANT{i+1}_EXT',2:'GND'},g)
  d.R('1k',f'GRANT{i+1}',f'GRANT{i+1}_EXT',x,52,g)
 return d

# Deterministic output helpers.
COPPER=['F.Cu','B.Cu']

def make_dsn(d,folder):
 nm=d.netmap();lines=[f'(pcb {d.name}', '(parser (string_quote ") (space_in_quoted_tokens on) (host_cad "Sharebox26 generator") (host_version "0.1"))','(resolution mm 1000)','(unit mm)','(structure']
 for i,L in enumerate(COPPER):lines.append(f'(layer {q(L)} (type signal) (property (index {i})))')

 for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]:
  for L in COPPER:lines.append(f'(keepout (circle {q(L)} 6 {x} {-y}))')
 lines += [f'(boundary (rect pcb 0 {-d.h} {d.w} 0))','(via VIA)','(rule (width 0.20) (clearance 0.15))',')','(placement']
 for c in d.parts:lines.append(f'(component {q(c["ref"])} (place {q(c["ref"])} {c["x"]} {-c["y"]} front 0))')
 lines+=[')','(library'];padstacks={}
 for c in d.parts:
  lines.append(f'(image {q(c["ref"])}')
  for z in d.pads(c):
   # Coordinates relative to placement; all footprints already rotated into geometry.
   w,h=z['w'],z['h']
   if c['rotation']%180:w,h=h,w
   key=f'P_{w}_{h}_{z["drill"]}';padstacks[key]=(w,h,z['drill'])
   lines.append(f'(pin {q(key)} {q(z["n"])} {z["ax"]-c["x"]:.4f} {c["y"]-z["ay"]:.4f})')
  lines.append(')')
 for key,(w,h,drill) in padstacks.items():
  lines.append(f'(padstack {q(key)}')
  for L in (COPPER if drill else ['F.Cu']):lines.append(f'(shape (rect {q(L)} {-w/2:.4f} {-h/2:.4f} {w/2:.4f} {h/2:.4f}))')
  lines.append('(attach off))')
 lines.append('(padstack VIA')
 for L in COPPER:lines.append(f'(shape (circle {q(L)} 0.6))')
 lines+=['(attach off))',')','(network']
 for net,pins in nm.items(): lines.append(f'(net {q(net)} (pins '+ ' '.join(f'{r}-{n}' for r,n in pins)+'))')
 power=[n for n in nm if n.startswith(('LOCK','CTRL')) and not n.endswith('_ADC')]
 power += ['GND'] if 'GND' not in power else []
 rest=[n for n in nm if n not in power]
 lines.append('(class default '+' '.join(q(n) for n in rest)+' (circuit (use_via VIA)) (rule (width 0.2) (clearance 0.15)))')
 lines.append('(class power '+' '.join(q(n) for n in power)+' (circuit (use_via VIA)) (rule (width 0.5) (clearance 0.15)))')
 lines+=[')','(wiring)',')'];(folder/(d.name+'.dsn')).write_text('\n'.join(lines))

# Minimal s-expression parser also used by route importer and structural checks.
def sexpr(s):
 ts=re.findall(r'"(?:\\.|[^"\\])*"|[^\s()]+|[()]',s);stack=[];root=None
 for t in ts:
  if t=='(':a=[];stack[-1].append(a) if stack else None;stack.append(a)
  elif t==')': root=stack.pop()
  else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
 assert not stack;return root

def pin_type(c,pin):
 name=c['names'].get(pin,'');net=c['pins'].get(pin);v=c['value'];n=int(pin)
 if c['ref'].startswith(('J','R','C','D','F','Q','SW','TP')):return 'passive'
 if not net:return 'no_connect'
 if name in ['GND','VSS','VDD','VCC','VS','VBAT','VREF','EP_GND']:return 'power_in'
 if v=='STM32G071RBT7':
  if name in ['PA13']:return 'bidirectional'
  if net in ['CURRENT1','CURRENT2','VIN_ADC','VS_ADC','RESET_N','UART_RX','SWCLK','SAFE_GRANT','ACTUATE','ID0','ID1','FAULT1_N','FAULT2_N'] or net.startswith(('DOOR','LATCH')):return 'input'
  return 'output'
 if v=='TPS4H160BQPWPRQ1':
  if name.startswith('OUT'):return 'power_out'
  return {'FAULT_N':'open_collector','CS':'output','CL':'passive'}.get(name,'input')
 if v=='THVD1410D':return {'R':'output','A':'bidirectional','B':'bidirectional'}.get(name,'input')
 if v=='CD74HC238PW':return 'output' if name.startswith('Y') else 'input'
 if v=='SN74LVC1G74DCUR':return 'output' if name in ['Q','Q_N'] else 'input'
 if v.startswith('LTC6993'):return 'output' if n==6 else 'input' if n==1 else 'passive'
 if v=='R-78E3.3-0.5':return 'power_out' if n==3 else 'power_in'
 if v in ['SN74HC08PW','SN74HC14PW']:
  if n in [7,14]:return 'power_in'
  outputs=([3,6,8,11] if '08' in v else [2,4,6,8,10,12]);return 'output' if n in outputs else 'input'
 if v=='TPS3808G33DBVR':return 'open_collector' if n==1 else 'power_in' if n in [2,6] else 'input'
 return 'passive'

def write_schematic(d,folder):
 # Embedded rectangular pin symbols keep verified physical pin numbers visible.
 groups=collections.defaultdict(list)
 for c in d.parts:groups[c['group']].append(c)
 rootid=uid(d.name);alllibs=[];sheets=[]
 for idx,(group,parts) in enumerate(groups.items(),1):
  sheetid=uid(d.name+'/'+group);file=group+'.kicad_sch';sheetuuid=uid(d.name+'/sheet/'+group)
  libs=[];items=[]
  # Each sheet A2, six columns. Large MCU takes the first column by itself.
  heights=[0]*3
  for c in sorted(parts,key=lambda z:-len(FPS[z['fp']])):
   pads=FPS[c['fp']];n=len(pads);left=pads[:math.ceil(n/2)];right=pads[math.ceil(n/2):];h=max(len(left),len(right))*2.54+5.08;col=min(range(3),key=lambda k:heights[k]);x=45+col*93;y=24+heights[col]+h/2;heights[col]+=h+17
   assert y+h/2<395,(group,c['ref'],y,h)
   libname='Draft_'+c['ref'];libid='Sharebox26_Draft:'+libname
   pinsym=[];pincoords=[]
   for side,ls in [('L',left),('R',right)]:
    for j,z in enumerate(ls):
     py=(j-(len(ls)-1)/2)*2.54;px=-14 if side=='L' else 14;rot=0 if side=='L' else 180;pin=z['n'];name=c['names'].get(pin,'P'+pin)
     typ=pin_type(c,pin)
     pinsym.append(f'(pin {typ} line (at {px} {-py:.4f} {rot}) (length 2.54) (name {q(name)} (effects (font (size 0.85 0.85)))) (number {q(pin)} (effects (font (size 0.85 0.85)))))')
     pincoords.append((pin,px,py,side))
   libs.append(f'(symbol {q(libid)} (pin_names (offset 0.5)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 0 0) (effects (font (size 1 1)))) (property "Value" {q(c["value"])} (at 0 -3 0) (effects (font (size 1 1)))) (symbol {q(libname+"_0_1")} (rectangle (start -11.46 {h/2:.4f}) (end 11.46 {-h/2:.4f}) (stroke (width .254) (type default)) (fill (type background)))) (symbol {q(libname+"_1_1")} '+''.join(pinsym)+'))')
   symboluuid=uid(d.name+'/'+c['ref']);items.append(f'(symbol (lib_id {q(libid)}) (at {x} {y:.4f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {q(symboluuid)}) (property "Reference" {q(c["ref"])} (at {x} {y-h/2-2:.4f} 0) (effects (font (size 1 1)))) (property "Value" {q(c["value"])} (at {x} {y+h/2+2:.4f} 0) (effects (font (size 1 1)))) (property "Footprint" {q("Sharebox26_Draft:"+c["fp"])} (at {x} {y} 0) (effects (font (size 1 1)) hide)) (property "Comment" {q(jlc_comment(c["value"]))} (at {x} {y:.4f} 0) (effects (font (size 1 1)) hide)) (property "JLC_Footprint" {q(JLC_FP[c["fp"]])} (at {x} {y:.4f} 0) (effects (font (size 1 1)) hide)) (property "JLC_Place" {q(jlc_place(c["fp"]))} (at {x} {y:.4f} 0) (effects (font (size 1 1)) hide)) '+''.join(f'(pin {q(z["n"])} (uuid {q(uid(symboluuid+"/"+z["n"]))}))' for z in pads)+f' (instances (project {q(d.name)} (path {q("/"+rootid+"/"+sheetuuid)} (reference {q(c["ref"])}) (unit 1)))))')
   for pin,px,py,side in pincoords:
    xx=x+px;yy=y+py;net=c['pins'].get(pin)
    if net:
     ex=xx+(-3 if side=='L' else 3);items.append(f'(wire (pts (xy {xx} {yy:.4f}) (xy {ex} {yy:.4f})) (stroke (width 0) (type default)) (uuid {q(uid(symboluuid+pin+"wire"))}))')
     # Local labels deliberately global type: connectivity crosses sheets by exact net name.
     ang=0 if side=='L' else 180
     items.append(f'(global_label {q(net)} (shape bidirectional) (at {ex} {yy:.4f} {ang}) (effects (font (size .85 .85)) (justify {"right" if side=="L" else "left"})) (uuid {q(uid(symboluuid+pin+"label"))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {yy:.4f} {ang}) (effects (font (size 1 1)) hide)))')
     from schematic_notes import note_for, text_item
     body=note_for(c['ref'], pin, x, len(pads))
     if body:
      tx=ex+(-9 if side=='L' else 9); just='right bottom' if side=='L' else 'left bottom'
      items.append(text_item(body, tx, yy, just, d.name+'/'+c['ref']+'/'+pin))
    else:items.append(f'(no_connect (at {xx} {yy:.4f}) (uuid {q(uid(symboluuid+pin+"NC"))}))')
  from schematic_notes import BANNERS, text_item as banner_item
  if group in BANNERS: items.append(banner_item(BANNERS[group], 12, 8, 'left bottom', d.name+'/'+group+'/banner'))
  content=f'(kicad_sch (version 20250114) (generator "sharebox26-draft") (uuid {q(sheetid)}) (paper "A3" portrait) (title_block (title {q(d.name+" / "+group)}) (date "2026-12-14") (rev "0.1 DRAFT") (comment 1 "NOT FOR FABRICATION. Connector text says where each pin goes. Net labels still connect globally.") (comment 2 "Generic embedded symbols: native ERC pin-type review still required.")) (lib_symbols '+''.join(libs)+')'+''.join(items)+')'
  (folder/file).write_text(content)
  sx=20+(idx-1)%3*85;sy=25+(idx-1)//3*38
  sheets.append(f'(sheet (at {sx} {sy}) (size 75 25) (stroke (width .1524) (type default)) (fill (color 0 0 0 0)) (uuid {q(sheetuuid)}) (property "Sheetname" {q(group)} (at {sx} {sy-1} 0) (effects (font (size 1 1)) (justify left bottom))) (property "Sheetfile" {q(file)} (at {sx} {sy+26} 0) (effects (font (size 1 1)) (justify left top))) (instances (project {q(d.name)} (path {q("/"+rootid)} (page {q(idx+1)})))))')
  sexpr(content)
 root=f'(kicad_sch (version 20250114) (generator "sharebox26-draft") (uuid {q(rootid)}) (paper "A4") (title_block (title {q(d.name)}) (date "2026-12-14") (rev "0.1 DRAFT")) (lib_symbols)'+''.join(sheets)+')'
 (folder/(d.name+'.kicad_sch')).write_text(root);sexpr(root)

# Reference labels that otherwise land on a solder-mask opening. Offsets are
# from the default position, and only apply to the node board.
NODE_SILK={
 'C4':(1.2,0),'J4':(1.8,0),'SW3':(2.4,0),'R11':(-2.4,0),'J3':(0,-5.6),
 'U9':(-3.2,-4),'R29':(3.2,-3.2),'D7':(1.2,1.2),'JL01':(0,1.2),'JL02':(0,1.2),
 'JL04':(0,1.2),'R38':(3.2,-3.2),'JL05':(0,1.2),'JL06':(0,1.2),'JL07':(0,1.2),
 'JL08':(0,1.2),'D38':(1.2,1.2),'C38':(-3.2,-3.2), 'R73':(1.2,0),'C40':(-1.2,0),
}
# Silk "1" beside pad 1, in the footprint's own coordinates. An 0.8 mm glyph
# occupies about 1.0 x 1.4 mm, so crowded parts get a node-specific spot.
PIN1_FP={
 'SOT23':(-2.11,-2.00),'SOT23_6':(-2.11,-2.00),'SOIC8':(-4.07,-2.87),
 'VSSOP8':(-2.55,-1.59),'TSSOP14':(-4.85,-2.08),'TSSOP16':(-4.16,-3.26),
 'HTSSOP28_EP':(-3.90,-6.41),'LQFP64':(-6.67,-5.89),'SIP3':(-4.38,-1.06),
}
NODE_PIN1={
 'D50':(-3.01,-0.72),'D51':(-2.01,-4.35),'D38':(-2.31,-4.29),'D39':(-2.18,-2.55),
 'U3':(-4.35,-2.20),'U8':(-3.96,-3.40),'U9':(-3.47,-1.55),'U11':(-4.04,-5.11),
 'U5':(-4.54,-3.95),
}
def pin1_at(d,c):
 if c['fp'] not in PIN1_FP:return None
 if d.name=='SB26_NODE8_DRAFT' and c['ref'] in NODE_PIN1:return NODE_PIN1[c['ref']]
 return PIN1_FP[c['fp']]

def sheet_origin(d):
 # KiCad's A4 sheet is 297 x 210 mm. A board drawn from (0, 0) sits on the
 # corner and crosses the 10 mm drawing-sheet frame.
 return (297-d.w)/2,(210-d.h)/2

def make_board(d,folder,routes=None):
 nm=d.netmap();ni={n:i+1 for i,n in enumerate(nm)};ox,oy=sheet_origin(d)
 lines=['(kicad_pcb (version 20240108) (generator "sharebox26-draft") (general (thickness 1.6)) (paper "A4")',
 '(title_block (title "Sharebox26 DRAFT - NOT FOR FABRICATION") (date "2026-12-14") (rev "0.1"))',
 '(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user) (48 "B.Fab" user) (49 "F.Fab" user))',
 '(setup (pad_to_mask_clearance 0.05) (solder_mask_min_width 0.1) (aux_axis_origin {ox} {oy+d.h}))','(net 0 "")']
 lines += [f'(net {i} {q(n)})' for n,i in ni.items()]
 for c in d.parts:
  lines.append(f'(footprint {q("Sharebox26_Draft:"+c["fp"])} (layer "F.Cu") (tstamp {q(uid(d.name+c["ref"]))}) (at {c["x"]+ox} {c["y"]+oy}) (attr {"through_hole" if any(z["drill"] for z in FPS[c["fp"]]) else "smd"})')
  bb=body(c)
  lines.append(f'(fp_rect (start {bb[0]} {bb[1]}) (end {bb[2]} {bb[3]}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))')
  lines.append(f'(path {q("/"+uid(d.name)+"/"+uid(d.name+"/sheet/"+c["group"])+"/"+uid(d.name+"/"+c["ref"]))})')
  dx,dy=NODE_SILK.get(c['ref'],(0,0)) if d.name=='SB26_NODE8_DRAFT' else (0,0)
  lines.append(f'(fp_text reference {q(c["ref"])} (at {dx} {bb[1]-.8+dy}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness .12))))')
  p1=pin1_at(d,c)
  if p1:lines.append(f'(fp_text user "1" (at {p1[0]} {p1[1]}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
  lines.append(f'(fp_text value {q(c["value"])} (at 0 3.8) (layer "F.Fab") (effects (font (size .8 .8) (thickness .1))))')
  for field,text in (('Comment',jlc_comment(c['value'])),('JLC_Footprint',JLC_FP[c['fp']]),('JLC_Place',jlc_place(c['fp']))):
   lines.append(f'(property {q(field)} {q(text)} (at 0 0 0) (layer "F.Fab") (hide yes) (uuid {q(uid(d.name+"/"+c["ref"]+"/"+field))}) (effects (font (size 0.8 0.8) (thickness 0.1))))')
  # All actual footprints embedded, pad1 square PTH. Body/courtyard review not certified.
  for z in d.pads(c):
   net=z['net'];pn=f'(net {ni[net]} {q(net)})' if net else '';pth=bool(z['drill']);w,h=z['w'],z['h']
   if c['rotation']%180:w,h=h,w
   lines.append(f'(pad {q(z["n"])} {"thru_hole" if pth else "smd"} rect (at {z["ax"]-c["x"]:.4f} {z["ay"]-c["y"]:.4f}) (size {w} {h}) '+(f'(drill {z["drill"]}) ' if pth else '')+f'(layers {"\"*.Cu\" \"*.Mask\"" if pth else "\"F.Cu\" \"F.Paste\" \"F.Mask\""}) '+pn+')')
  lines.append(')')
 for a,b in [((ox,oy),(d.w+ox,oy)),((d.w+ox,oy),(d.w+ox,d.h+oy)),((d.w+ox,d.h+oy),(ox,d.h+oy)),((ox,d.h+oy),(ox,oy))]:lines.append(f'(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width .05) (type default)) (layer "Edge.Cuts") (tstamp {q(uid(d.name+str(a)))}))')
 for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]:
  lines.append(f'(footprint "Sharebox26_Draft:MountingHole_3.2mm_DRAFT" (layer "F.Cu") (at {x+ox} {y+oy}) (attr exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))')
 lines.append(f'(gr_text "{d.name}  v0.1  REVIEW ONLY" (at {d.w/2+ox} {d.h-1.5+oy}) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))')
 if routes:
  for net,L,w,pts in routes['wires']:
   for a,b in zip(pts,pts[1:]):lines.append(f'(segment (start {a[0]+ox:.4f} {a[1]+oy:.4f}) (end {b[0]+ox:.4f} {b[1]+oy:.4f}) (width {w:.4f}) (layer {q(L)}) (net {ni[net]}))')
  for net,x,y,sz in routes['vias']:lines.append(f'(via (at {x+ox:.4f} {y+oy:.4f}) (size {sz}) (drill .3) (layers "F.Cu" "B.Cu") (net {ni[net]}))')
 if routes and routes.get('ground_triangles'):
  # Graphic polygons, not a KiCad zone: KiCad 8 refills a zone and pulls this pour inside the 0.15 mm gap.
  for i,tri in enumerate(routes['ground_triangles']):
   pts=''.join(f'(xy {x+ox:.6f} {y+oy:.6f}) ' for x,y in tri)
   lines.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type solid)) (fill solid) (layer "B.Cu") (tstamp {q(uid(d.name+"/gnd/"+str(i)))}))')
 lines.append(')');content='\n'.join(lines);sexpr(content);(folder/(d.name+'.kicad_pcb')).write_text(content)
 # Minimal project settings. Numerical rule checking still done independently, no native KiCad claim.
 (folder/(d.name+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':d.name+'.kicad_pro','version':1},'net_settings':{'classes':[{'name':'Default','clearance':.15,'track_width':.2,'via_diameter':.6,'via_drill':.3}],'version':3}},indent=2))

def write_data(d,folder):
 (folder/'design.json').write_text(json.dumps(dict(name=d.name,width_mm=d.w,height_mm=d.h,parts=d.parts,nets=d.netmap()),ensure_ascii=False,indent=2))
 with (folder/'BOM.csv').open('w') as f:
  w=csv.writer(f,lineterminator="\n");w.writerow(['Reference','Value / draft MPN','Footprint','Quantity per board','Status','Sheet','Comment','JLC_Footprint','JLC_Place'])
  for c in d.parts:w.writerow([c['ref'],c['mpn'],c['fp'],1,'DRAFT_REQUIRES_REVIEW',c['group'],jlc_comment(c['value']),JLC_FP[c['fp']],jlc_place(c['fp'])])
 with (folder/'NETLIST.csv').open('w') as f:
  w=csv.writer(f,lineterminator="\n");w.writerow(['Net','Reference','Physical pin'])
  for net,ps in d.netmap().items():
   for r,n in ps:w.writerow([net,r,n])
 # KiCad XML netlist for independent import/inspection.
 import xml.etree.ElementTree as ET
 root=ET.Element('export',version='D');cs=ET.SubElement(root,'components');ns=ET.SubElement(root,'nets')
 for c in d.parts:
  cc=ET.SubElement(cs,'comp',ref=c['ref']);ET.SubElement(cc,'value').text=c['value'];ET.SubElement(cc,'footprint').text='Sharebox26_Draft:'+c['fp']
 for i,(net,ps) in enumerate(d.netmap().items(),1):
  nn=ET.SubElement(ns,'net',code=str(i),name=net)
  for r,n in ps:ET.SubElement(nn,'node',ref=r,pin=n)
 ET.indent(root);ET.ElementTree(root).write(folder/(d.name+'.net'),encoding='utf-8',xml_declaration=True)
 if hasattr(d,'alloc'):(folder/'MCU_ALLOCATION.json').write_text(json.dumps(d.alloc,indent=2))

def body(c):
 ps=FPS[c['fp']];x1=min(z['x']-z['w']/2 for z in ps);x2=max(z['x']+z['w']/2 for z in ps);y1=min(z['y']-z['h']/2 for z in ps);y2=max(z['y']+z['h']/2 for z in ps)
 if c['fp']=='SIP3':x1,x2,y1,y2=-6,6,-5,5
 elif c['fp'].startswith('TERM'):y1,y2=-4,4
 elif c['fp']=='C_RADIAL8_P3.5':x1,x2,y1,y2=-4,4,-4,4
 elif c['fp']=='FUSE_5x20':y1,y2=-4,4
 elif c['fp'].startswith(('HDR','SWD')):y1,y2=-1.5,1.5
 elif c['fp']=='LQFP64':x1,x2,y1,y2=-6.6,6.6,-6.6,6.6
 return x1-.4,y1-.4,x2+.4,y2+.4

def pack(d):
 # Keep packages close to the intended functional blocks; prevent body/courtyard collisions.
 placed=[]
 for c in sorted(d.parts,key=lambda c:(0 if c['ref'].startswith(('U','J','F','SW','Q')) else 1,-len(FPS[c['fp']]))):
  bb=body(c);ox,oy=c['x'],c['y'];found=False
  offsets=[(0,0)]
  for r in range(1,31):
   offsets += [(dx,dy) for dx in range(-r,r+1) for dy in [-r,r]]+[(dx,dy) for dy in range(-r+1,r) for dx in [-r,r]]
  offsets.sort(key=lambda a:a[0]*a[0]+a[1]*a[1])
  for dx,dy in offsets:
   x=ox+dx;y=oy+dy;a=(x+bb[0],y+bb[1],x+bb[2],y+bb[3])
   if min(a[0],a[1])<2 or a[2]>d.w-2 or a[3]>d.h-3:continue
   if any(not(a[2]<b[0] or a[0]>b[2] or a[3]<b[1] or a[1]>b[3]) for b in placed):continue
   if any(a[0]<hx+3 and a[2]>hx-3 and a[1]<hy+3 and a[3]>hy-3 for hx,hy in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]):continue
   c['x']=x;c['y']=y;placed.append(a);found=True;break
  assert found,c['ref']
 # Functional pin names for the detailed schematics.
 for c in d.parts:
  if c['value']=='TPS4H160BQPWPRQ1':
   ns=['GND','NC','IN1','IN2','IN3','IN4','SEH','SEL','FAULT_N','CS','CL','GND','THER','DIAG_EN','OUT4','OUT4','OUT3','OUT3','NC','VS','VS','VS','VS','NC','OUT2','OUT2','OUT1','OUT1','EP_GND']
   c['names']={str(i+1):n for i,n in enumerate(ns)}
  elif c['value']=='THVD1410D':c['names']=dict(zip(map(str,range(1,9)),['R','RE_N','DE','D','GND','A','B','VCC']))
  elif c['value']=='CD74HC238PW':c['names']=dict(zip(map(str,range(1,17)),['A0','A1','A2','G0_N','G1_N','G2','Y7','GND','Y6','Y5','Y4','Y3','Y2','Y1','Y0','VCC']))
  elif c['value']=='SN74LVC1G74DCUR':c['names']=dict(zip(map(str,range(1,9)),['CLK','D','Q_N','GND','Q','CLR_N','PRE_N','VCC']))
  elif c['value'].startswith('LTC6993'):c['names']=dict(zip(map(str,range(1,7)),['TRIG','GND','SET','DIV','VCC','OUT']))
  elif c['value']=='AO4407A':c['names']=dict(zip(map(str,range(1,9)),['S','S','S','G','D','D','D','D']))
  elif c['value']=='SN74HC08PW':c['names']=dict(zip(map(str,range(1,15)),['A1','B1','Y1','A2','B2','Y2','GND','Y3','A3','B3','Y4','A4','B4','VCC']))
  elif c['value']=='SN74HC14PW':c['names']=dict(zip(map(str,range(1,15)),['A1','Y1','A2','Y2','A3','Y3','GND','Y4','A4','Y5','A5','Y6','A6','VCC']))
  elif c['value']=='R-78E3.3-0.5':c['names']={'1':'VIN','2':'GND','3':'VOUT'}
  elif c['value']=='2N7002':c['names']={'1':'G','2':'S','3':'D'}
  elif c['ref'].startswith('J'):c['names']={n:net or 'NC' for n,net in c['pins'].items()}

def footprint_library(ds):
 folder=BASE/'Sharebox26_Draft.pretty';folder.mkdir(exist_ok=True)
 for fp in sorted({c['fp'] for d in ds for c in d.parts}):
  ps=FPS[fp];b=body({'fp':fp});attr='through_hole' if any(z['drill'] for z in ps) else 'smd';lines=[f'(footprint {q(fp)} (version 20240108) (generator "sharebox26-draft") (layer "F.Cu") (attr {attr})',f'(fp_text reference "REF**" (at 0 {b[1]-.8}) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',f'(fp_text value {q(fp)} (at 0 {b[3]+.8}) (layer "F.Fab") (effects (font (size .8 .8) (thickness .1))))',f'(fp_rect (start {b[0]} {b[1]}) (end {b[2]} {b[3]}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
  if fp in PIN1_FP:lines.append(f'(fp_text user "1" (at {PIN1_FP[fp][0]} {PIN1_FP[fp][1]}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
  for z in ps:
   pth=bool(z['drill']);layers='"*.Cu" "*.Mask"' if pth else '"F.Cu" "F.Paste" "F.Mask"';drill=f'(drill {z["drill"]})' if pth else ''
   lines.append(f'(pad {q(z["n"])} {"thru_hole" if pth else "smd"} rect (at {z["x"]} {z["y"]}) (size {z["w"]} {z["h"]}) {drill} (layers {layers}))')
  lines.append(')');(folder/(fp+'.kicad_mod')).write_text(''.join(lines))
 (folder/'MountingHole_3.2mm_DRAFT.kicad_mod').write_text('(footprint "MountingHole_3.2mm_DRAFT" (version 20240108) (generator "sharebox26-draft") (layer "F.Cu") (attr exclude_from_pos_files exclude_from_bom)(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))')
 for sub in ['node8','master-interface']:(BASE/sub/'fp-lib-table').write_text('(fp_lib_table (lib (name "Sharebox26_Draft") (type "KiCad") (uri "${KIPRJMOD}/../Sharebox26_Draft.pretty") (options "") (descr "Review-only footprints; exact ordered parts must be checked")))')

def main():
 ds=[node(),master()];footprint_library(ds)
 for d,sub in zip(ds,['node8','master-interface']):
  pack(d);folder=BASE/sub;folder.mkdir(exist_ok=True);write_schematic(d,folder);make_dsn(d,folder);make_board(d,folder);write_data(d,folder);print(d.name,len(d.parts),'components',len(d.netmap()),'nets')
if __name__=='__main__':main()
