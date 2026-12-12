"""R49 prototype: USB-powered C3/carrier, separate OLED, flat GPS, antenna up."""
from pathlib import Path
import cadquery as cq
import trimesh
out=Path(__file__).resolve().parents[1]/'case/generated'; out.mkdir(parents=True,exist_ok=True)
L,W,H=80.,43.,34.
# Measured datums: view into the C3 USB port, C3 above carrier.
carrier_y,carrier_z=2.85,4.
carrier_depth,carrier_width=23.3,37.3
usb_A,usb_B,usb_C=13.8,19.2,2.5
carrier_x=usb_C # Socket front equals case outside face X0.
carrier_shift=carrier_x-3.0 # Move all R37 carrier retention features with the PCB.

usb_front=carrier_x-usb_C
usb_center_y=carrier_y+usb_B
usb_bottom=carrier_z+usb_A
usb_width,usb_height,usb_depth=8.94,3.16,7.58 # nominal shell; not user-measured
c3_x,c3_y,c3_z=usb_front+1.75,usb_center_y-9,usb_bottom-1.3
insert_bore,insert_depth=3.9,3.2 # M3 x 3 mm long x 4.2 mm OD; coupon first
screw_length=4.
usb_opening_width,usb_opening_height=10.,4.4
usb_plug_corner_radius=1.3
screw_tip_bore=3.3
oled_screw_pocket_depth=4.4 # legacy direct-mount allowance
oled_locating_tip_diameter=2.5
oled_locating_tip_height=1.2
gps_screw_pocket_depth=4.0 # 5 - 1.6 PCB + 0.6 tip allowance

def pocket_cutter(x,y,face,direction,total_depth,seat_diameter=None):
 bore_d=insert_bore if seat_diameter is None else seat_diameter
 # Insert seat and smaller screw-tip clearance form one blind, stepped bore.
 seat=cq.Workplane('XY').center(x,y).circle(bore_d/2).extrude(direction*(insert_depth+.02)).translate((0,0,face-direction*.01))
 tip=cq.Workplane('XY').center(x,y).circle(screw_tip_bore/2).extrude(direction*(total_depth-insert_depth+.2)).translate((0,0,face+direction*(insert_depth-.2)))
 # Short entry chamfer guides the insert without enlarging the whole seat.
 entry=(cq.Workplane('XY').center(x,y).circle(bore_d/2+.2).workplane(offset=direction*.3)
        .circle(bore_d/2).loft().translate((0,0,face)))
 return seat.union(tip).union(entry)

def insert_z(x,y,z):
 return cq.Workplane('XY').center(x,y).circle(insert_bore/2).extrude(insert_depth+.01).translate((0,0,z))

main_top,main_seam,pod_seam=34.,32.,32.
def box(x,y,z,dx,dy,dz):
 return cq.Workplane('XY').box(dx,dy,dz,centered=(False,False,False)).translate((x,y,z))
def rb(x,y,z,dx,dy,dz,r): return box(x,y,z,dx,dy,dz).edges('|Z').fillet(r)
def overlap(a,b): return sum(s.Volume() for s in a.intersect(b).solids().vals())
def front(z,h): return rb(0,0,z,48,43,h,5)
def pod(z,h,expand=0): return rb(43-expand,0-expand,z,37+2*expand,43+2*expand,h,6+expand)

base=front(0,main_seam).union(pod(0,pod_seam))
base=base.cut(rb(2,2,2,44,39,38,3)).cut(rb(45,2.,2,33,39,41,4))
base=base.cut(box(44,32.,7.5,4.2,7.1,17))
# Local internal corner relief for the measured carrier footprint.
# These cuts precede the support pads so their Z4 seating faces stay intact.
for y in (carrier_y-.25,carrier_y+carrier_width-2.25):
 base=base.cut(box(carrier_x-.25,y,3.8,3.75,2.5,2.05))
# Shallow inside-wall recess for the C3 PCB overhang; outer wall stays closed
# except for the existing USB opening. The socket face stays exactly flush.
base=base.cut(box(c3_x-.25,c3_y-.25,c3_z-.2,2.5,18.5,1.6))
bezel=front(main_seam,2).cut(pod(31.9,2.2,.2))
lip=rb(2.3,2.3,30,43.4,38.4,2,2.7).cut(rb(3.5,3.5,29.8,41,36,2.5,1.5))
bezel=bezel.union(lip.cut(pod(29.7,3,.2)))
rear_cap=pod(pod_seam,2)
rear_lip=rb(45.3,2.3,30,32.4,38.4,2,3.7).cut(rb(46.5,3.5,29.8,30,36,2.5,2.5))
rear_cap=rear_cap.union(rear_lip)

# OLED header faces rear open bay; rotated 180 degrees from the R31 mounting.
# The PCB hole pattern is unchanged; the active window follows the drawing offset.
# PCB 24.7 x 27, active area 21.74 x 10.864, from the supplied drawing.
screen_center=(27.988,21.5)
# Flush OLED: PCB underside Z30.5, front Z31.7, glass face Z34.
# The PCB fits a shallow locating pocket with 0.2 mm clearance per side.
# Front stop is on the PCB margins, never across the glass.
oled_holes=[(x,y) for x in (15.,38.) for y in (11.25,31.75)]
collar=box(11.6,7.75,29.8,29.8,27.5,2.4)
pcb_pocket=box(12.8,8.95,29.7,27.4,25.1,2.)
collar=collar.cut(pcb_pocket)
bezel=bezel.union(collar)
# Full glass opening is cut through both the lid and front seating ledges.
bezel=bezel.cut(box(17.82,8.93,29.7,17.3,25.14,4.5))
# Two lid inserts: one at each short end of the PCB, outside the board.
frame_axes=[(8.8,21.5),(44.5,21.5)]
for x,y in frame_axes:
 post=cq.Workplane('XY').center(x,y).circle(4.).extrude(6.4).translate((0,0,27.5))
 bezel=bezel.union(post)
# Rear retaining ring leaves the center and rear header/wire path open.
oled_frame=box(5.5,9.25,25.3,41.2,4.,2.2).union(box(5.5,29.75,25.3,41.2,4.,2.2))
oled_frame=oled_frame.union(box(5.5,11.25,25.3,6.,20.5,2.2))
oled_frame=oled_frame.union(box(42.3,11.25,25.3,4.4,20.5,2.2))
for x,y in oled_holes:
 # Pads back the bare mounting-hole areas, with 0.1 mm nominal free play.
 pad=cq.Workplane('XY').center(x,y).circle(2.).extrude(5.1).translate((0,0,25.3))
 oled_frame=oled_frame.union(pad)
 # Narrow locating tip enters the hole; the broad shoulder stays behind PCB.
 tip=cq.Workplane('XY').center(x,y).circle(oled_locating_tip_diameter/2).extrude(oled_locating_tip_height-.13).translate((0,0,30.38))
 lead=(cq.Workplane('XY').center(x,y).circle(oled_locating_tip_diameter/2)
       .workplane(offset=.15).circle(oled_locating_tip_diameter/2-.15).loft().translate((0,0,30.4+oled_locating_tip_height-.15)))
 oled_frame=oled_frame.union(tip).union(lead)
for x,y in frame_axes:
 oled_frame=oled_frame.cut(cq.Workplane('XY').center(x,y).circle(1.7).extrude(2.4).translate((0,0,25.2)))

# Carrier supports now follow the 37.3 mm-wide USB-facing edge.
for x in (carrier_x,carrier_x+carrier_depth-1.6):
 for y in (carrier_y,carrier_y+carrier_width-2):
  base=base.union(box(x,y,1.9,1.6,2,2.1))
# Fixed front lips capture the bare PCB edge, below the C3 sockets.
carrier_retainers={}
carrier_retainer_axes=[(30.2,13.5),(30.2,28.5)]
for y in (13.5,28.5):
 neck=box(1.9+carrier_shift,y-2.,1.9,.85,4.,5.55)
 lip_front=box(1.9+carrier_shift,y-2.,5.85,1.9,4.,1.6)
 base=base.union(neck).union(lip_front)
 # Guides sit 0.25 mm outside each long PCB edge and clear the plug rows.
for x in (10.+carrier_shift,20.+carrier_shift):
 base=base.union(box(x,1.9,1.9,4.,.7,3.95))
 base=base.union(box(x,40.4,1.9,4.,.7,3.95))
for idx,(x,y) in enumerate(carrier_retainer_axes,1):
 post=cq.Workplane('XY').center(x,y).circle(4.).extrude(3.95).translate((0,0,1.9))
 foot=cq.Workplane('XY').center(x,y).circle(4.8).extrude(1.1).translate((0,0,1.9))
 stop=box(26.55+carrier_shift,y-2.,1.9,3.65,4.,3.95)
 base=base.union(post).union(foot).union(stop)
 cap=rb(25.3+carrier_shift,y-3.1,5.85,8.6,6.2,2.2,.6)
 cap=cap.cut(cq.Workplane('XY').center(x,y).circle(1.7).extrude(2.5).translate((0,0,5.75)))
 carrier_retainers[f'carrier-retainer-{idx}']=cap

# Socket location derives from A, B and C, not the carrier's connector.
usb_cut=box(-1,usb_center_y-usb_opening_width/2,usb_bottom+usb_height/2-usb_opening_height/2,10,usb_opening_width,usb_opening_height).edges('|X').fillet(usb_plug_corner_radius)
base=base.cut(usb_cut)

# Flat GPS PCB underside at Z8; measured hole pitch 20.5 X by 30.5 Y.
gps_pcb_z=8.
gps_holes=[(x,y) for x in (50.5,71.0) for y in (6.25,36.75)]

def latch_pair(cover,x,width,seam,oy,span):
 global base
 for mirrored in (False,True):
  tab=box(x,oy+2.3,seam-10,width,2.4,10.2)
  hook=(cq.Workplane('YZ').polyline([(oy+2.3,seam-10),(oy+4.7,seam-10),
       (oy+4.7,seam-8.2),(oy+1.65,seam-8.2),(oy+1.65,seam-8.8)])
       .close().extrude(width).translate((x,0,0)))
  pocket=box(x-.3,oy+1.45,seam-10.15,width+.6,.75,2.2)
  clear=box(x-.4,oy+2.2,seam-2.3,width+.8,3.1,2.3)
  braces=cq.Workplane('XY')
  for ex in (x,x+width-1.2):
   braces=braces.union(cq.Workplane('YZ').polyline([(oy+4.5,seam-4),(oy+4.5,seam+.2),
           (oy+6.7,seam+.2)]).close().extrude(1.2).translate((ex,0,0)))
  if mirrored:
   tab=tab.mirror('XZ',(0,oy+span/2,0)); hook=hook.mirror('XZ',(0,oy+span/2,0))
   pocket=pocket.mirror('XZ',(0,oy+span/2,0)); clear=clear.mirror('XZ',(0,oy+span/2,0))
   braces=braces.mirror('XZ',(0,oy+span/2,0))
  cover=cover.cut(clear).union(tab).union(hook).union(braces); base=base.cut(pocket)
 return cover
def connector_clear_latch_pair(cover,x,width):
 global base
 # Upright front pair remains at the original X4-12 side positions.
 # Plug bodies end Z24; the clip begins Z26 after an inward wire bend.
 for mirrored in (False,True):
  tab=box(x,2.3,26.,width,2.4,6.2)
  hook=(cq.Workplane('YZ').polyline([(2.3,26.),(4.7,26.),(4.7,27.8),
          (1.75,27.8),(1.75,27.2)]).close().extrude(width).translate((x,0,0)))
  pocket=box(x-.3,1.55,25.85,width+.6,.75,2.2)
  clear=box(x-.4,2.2,29.7,width+.8,3.1,2.3)
  braces=cq.Workplane('XY')
  for ex in (x,x+width-1.2):
   braces=braces.union(cq.Workplane('YZ').polyline([(4.5,29.3),(4.5,32.2),(6.7,32.2)]).close().extrude(1.2).translate((ex,0,0)))
  if mirrored:
   tab=tab.mirror('XZ',(0,21.5,0));hook=hook.mirror('XZ',(0,21.5,0));pocket=pocket.mirror('XZ',(0,21.5,0))
   clear=clear.mirror('XZ',(0,21.5,0));braces=braces.mirror('XZ',(0,21.5,0))
  cover=cover.cut(clear).union(tab).union(hook).union(braces)
  base=base.cut(pocket)
 return cover
bezel=connector_clear_latch_pair(bezel,4,8)
bezel=latch_pair(bezel,28,10,32,0,43)
rear_cap=latch_pair(rear_cap,67,8,32,0,43)
base=base.cut(box(19,-.2,31.3,5,1,.8))
base=base.cut(box(69,-.2,31.3,5,1,.8))

# Joined stepped lid replaces the upper wall at the transition.
base=base.cut(box(41,-.5,31.6,8,44,10.6))
inner=rb(45,2.,31.5,33,39,3,4)
step_region=box(41,-.5,31.6,8,44,2.6)
bridge=pod(31.8,2.2,.4).cut(inner).intersect(step_region)
flange=pod(31.8,2.2,.4).cut(inner).intersect(step_region)
lid=bezel.union(rear_cap).union(bridge).union(flange)

def inward_wire_route():
 # Reserved wire route transitions 2.15 mm inward in the 2 mm gap above
 # the plugs, then rises beside (not through) the restored clip.
 transition=(cq.Workplane('XY').workplane(offset=24.)
   .center(3.5+carrier_shift+22.3/2,carrier_y+2.65/2).rect(22.3,2.65)
   .workplane(offset=2.).center(0,2.15).rect(22.3,2.65).loft())
 return transition.union(box(3.5+carrier_shift,5.,26.,22.3,2.65,3.))

components={
 'carrier PCB':box(carrier_x,carrier_y,carrier_z,carrier_depth,carrier_width,1.6),
 'C3 PCB':box(c3_x,c3_y,c3_z,22.52,18.,1.2),
 'C3 components':box(c3_x+1.5,c3_y+1,c3_z+1.2,20,16,22-(c3_z+1.2)),
 'carrier socket row 1':box(4+carrier_shift,usb_center_y-8.89,5.6,19,2.54,c3_z-5.6),
 'carrier socket row 2':box(4+carrier_shift,usb_center_y+6.35,5.6,19,2.54,c3_z-5.6),
 'carrier Dupont clearance 1':box(3.5+carrier_shift,carrier_y,5.6,22.3,2.65,18.4),
 'carrier Dupont clearance 2':box(3.5+carrier_shift,carrier_y+carrier_width-2.65,5.6,22.3,2.65,18.4),
 'C3 wire routing 1':inward_wire_route(),
 'C3 wire routing 2':inward_wire_route().mirror('XZ',(0,21.5,0)),
 'USB shell':box(usb_front,usb_center_y-usb_width/2,usb_bottom,usb_depth,usb_width,usb_height),
 'OLED PCB':box(13,9.15,30.5,27,24.7,1.2),
 'OLED glass':box(18.02,9.13,31.7,16.9,24.74,2.3),
 'OLED active area':box(22.556,10.63,33.98,10.864,21.74,.02),
 'OLED Dupont clearance':box(37.2,16.39,18.5,2.6,10.22,12),
 'OLED wire bend clearance':box(35.2,15.39,13.5,6.6,12.22,5),
 'GPS PCB':box(47.7,3.55,gps_pcb_z,26.1,35.9,1.6),
 'GPS antenna':box(48.0,8.75,9.6,25.5,25.2,10.5),
 'GPS components':box(50.2,9.05,3,21.1,24.9,5),
 'GPS Dupont clearance':box(54.75,35.7,9.6,12.,3.3,16.4),
 'GPS wire bend clearance':box(54.0,33.7,26.,12.75,5.3,5.),
}
for x,y in oled_holes:
 hole=cq.Workplane('XY').center(x,y).circle(1.7).extrude(1.4).translate((0,0,30.4))
 components['OLED PCB']=components['OLED PCB'].cut(hole)
# Four direct screw mounts. No loose clamps, catches, or locating pegs.
gps_clamps={}
for x,y in gps_holes:
 post=cq.Workplane('XY').center(x,y).circle(3.5).extrude(6.1).translate((0,0,1.9))
 # Flatten only the inward side to clear the modeled underside components.
 if y<21.5: post=post.cut(box(x-4,9.,2.99,8,4,5.2))
 else: post=post.cut(box(x-4,30.,2.99,8,4,5.2))
 outward_y=y-2.7 if y<21.5 else y+2.7
 brace=(cq.Workplane('YZ').polyline([(outward_y,1.9),(y,1.9),(y,7.7)]).close().extrude(2.8).translate((x-1.4,0,0)))
 base=base.union(post).union(brace)
 # Insert and screw-tip cuts follow all base support unions.
 hole=cq.Workplane('XY').center(x,y).circle(1.7).extrude(1.8).translate((0,0,7.9))
 components['GPS PCB']=components['GPS PCB'].cut(hole)
 # GPS small-head M3 screw clearance, maximum 5.0 mm head diameter, separate from printable parts.
 components[f'GPS screw head {x} {y}']=cq.Workplane('XY').center(x,y).circle(2.5).extrude(2.4).translate((0,0,9.6))

# Final machining step: cuts must clear every adjoining support/collar solid.
pocket_checks=[]
for x,y in frame_axes:
 cutter=pocket_cutter(x,y,27.5,1,3.4)
 lid=lid.cut(cutter)
 pocket_checks.append(('OLED retaining frame',x,y,lid,cutter))
 components[f'OLED frame 4mm screw shaft {x} {y}']=cq.Workplane('XY').center(x,y).circle(1.5).extrude(screw_length).translate((0,0,26.3))
 components[f'OLED frame screw head {x} {y}']=cq.Workplane('XY').center(x,y).circle(2.8).extrude(2.4).translate((0,0,22.9))
for x,y in gps_holes:
 cutter=pocket_cutter(x,y,gps_pcb_z,-1,gps_screw_pocket_depth)
 base=base.cut(cutter)
 pocket_checks.append(('GPS',x,y,base,cutter))
 components[f'GPS 4mm screw shaft {x} {y}']=cq.Workplane('XY').center(x,y).circle(1.5).extrude(screw_length).translate((0,0,9.6-screw_length))
for x,y in carrier_retainer_axes:
 cutter=pocket_cutter(x,y,5.85,-1,3.4)
 base=base.cut(cutter)
 pocket_checks.append(('carrier',x,y,base,cutter))
 # Head bears on a 2.2 mm retainer; the 4 mm screw enters its post 1.8 mm.
 components[f'carrier 4mm screw shaft {x} {y}']=cq.Workplane('XY').center(x,y).circle(1.5).extrude(screw_length).translate((0,0,4.05))
 components[f'carrier screw head {x} {y}']=cq.Workplane('XY').center(x,y).circle(2.8).extrude(2.4).translate((0,0,8.05))
for name,x,y,part,cutter in pocket_checks:
 assert overlap(part,cutter)<.0001,(name,x,y,'blocked pocket')
 print(name,'pocket',x,y,'clear')
assert abs((screw_length-1.2)-2.8)<1e-9
assert abs((screw_length-1.6)-2.4)<1e-9
assert abs(main_top-34.)<1e-8
assert main_top-(27.5+3.4)>=1.2,'OLED insert front skin too thin'
assert gps_pcb_z-gps_screw_pocket_depth>=3.5,'GPS bore too close to floor'

for name,c in components.items():
 vol=overlap(base,c)+overlap(lid,c); print(name,'interference',round(vol,6))
 if vol>.0001:
  for label,p in (('base',base),('lid',lid)):
   for solid in p.intersect(c).solids().vals():
    b=solid.BoundingBox(); print(label,b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)
 assert vol<.0001,name
for v in base.intersect(lid).solids().vals():
 bb=v.BoundingBox();print('Case overlap bounds',v.Volume(),bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax)
assert overlap(base,lid)<.0001,'Case overlap'
# Independently verify six solid hooks and their matching retention ledges.
clip_checks=[]
for x,width,top,leading in ((4.,8.,27.8,1.75),(28.,10.,23.8,1.65),(67.,8.,23.8,1.65)):
 for mirrored in (False,True):
  probe=box(x+.2,leading-.02,top-.35,width-.4,2.01-leading,.36)
  if mirrored:probe=probe.mirror('XZ',(0,21.5,0))
  hook_piece=lid.intersect(probe)
  assert hook_piece.val().Volume()>.05,('missing clip',x,mirrored)
  assert overlap(base,hook_piece.translate((0,0,.6)))>.01,('missing catch ledge',x,mirrored)
  clip_checks.append((x,mirrored))
assert len(clip_checks)==6
print('SIX UPRIGHT CLIPS verified, with matching base catch ledges')
parts={'base':base,'one-piece-lid':lid,'oled-retaining-frame':oled_frame,**carrier_retainers}
assert overlap(oled_frame,base)<.0001,'frame/base'
assert overlap(oled_frame,lid)<.0001,'frame/lid'
for name,c in components.items():
 assert overlap(oled_frame,c)<.0001,('OLED frame',name,overlap(oled_frame,c))
for name,cap in carrier_retainers.items():
 assert overlap(cap,base)<.0001,(name,'base interference')
 assert overlap(cap,lid)<.0001,(name,'lid interference')
 for other_name,component in components.items():
  if 'screw head' in other_name or 'screw shaft' in other_name: continue
  assert overlap(cap,component)<.0001,(name,other_name)
assert abs(5.85-(carrier_z+1.6)-.25)<1e-9
print('Carrier captured: fixed front lips, side guides, two rear screw retainers; 0.25 mm PCB lift clearance')

for name,clamp in gps_clamps.items():
 assert overlap(clamp,base)<.0001,name+' base interference'
 assert overlap(clamp,lid)<.0001,name+' lid interference'
 for component in components.values(): assert overlap(clamp,component)<.0001,name+' hardware interference'
# The nominal USB shell must clear the wall and its opening must share its center.
assert abs((carrier_z+usb_A)-usb_bottom)<1e-9
assert abs((usb_center_y-carrier_y)-usb_B)<1e-9
assert abs((carrier_x-usb_front)-usb_C)<1e-9
assert abs(usb_front)<1e-9,'C3 socket must be flush with the case front'
assert overlap(base,components['USB shell'])<.0001
# Flush socket: the cable overmold stops at the external wall, X0.
usb_plug_approach=box(-12,usb_center_y-6.5,usb_bottom+usb_height/2-4.5,12.,13.,9.).edges('|X').fillet(1.5)
usb_plug_metal=box(-1,usb_center_y-4.15,usb_bottom+usb_height/2-1.3,7.,8.3,2.6).edges('|X').fillet(1.)
assert overlap(base,usb_plug_metal)<.0001,'USB plug metal entry blocked'
assert overlap(base,usb_plug_approach)<.0001,'USB plug housing blocked'
print('USB opening:',usb_opening_width,usb_opening_height,'flush exterior cable housing and 8.3 x 2.6 metal entry clear')
for route_name in ('OLED Dupont clearance','OLED wire bend clearance','C3 wire routing 1','C3 wire routing 2','GPS wire bend clearance'):
 for other_name in ('carrier PCB','C3 PCB','C3 components','carrier socket row 1','carrier socket row 2','carrier Dupont clearance 1','carrier Dupont clearance 2','OLED PCB','GPS PCB','GPS components','GPS antenna'):
  assert overlap(components[route_name],components[other_name])<.0001,(route_name,other_name)

for name,p in components.items():
 if name.startswith('GPS screw head'):
  for other in ('GPS antenna','GPS Dupont clearance','GPS wire bend clearance'):
   assert overlap(p,components[other])<.0001,(name,other)
assert len(gps_holes)==4
print('GPS direct insert pitch:',20.5,30.5)
print('Measured USB datum:',usb_front,usb_center_y,usb_bottom)

if __name__=='__main__':
 for name,p in parts.items():
  assert p.val().isValid() and len(p.solids().vals())==1,name
  q=p.rotate((0,0,0),(1,0,0),180) if name=='one-piece-lid' else p
  b=q.val().BoundingBox(); q=q.translate((-b.xmin,-b.ymin,-b.zmin))
  path=out/f'c3-{name}-r49.stl'; cq.exporters.export(q,str(path),tolerance=.03,angularTolerance=.1)
  mesh=trimesh.load(path); assert mesh.is_watertight,name
  print(name,mesh.extents.round(2),'watertight')
 assembly=cq.Assembly(name='C3-R49-provisional')
 for name,p in parts.items(): assembly.add(p,name=name)
 assembly.save(str(out/'c3-case-r49.step'))
 print('Provisional geometry checked; assembled stack and plug positions require physical confirmation.')
