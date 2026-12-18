"""Local scenic sets from level.json. Distances in metres, yaw in UE degrees."""
from collections import defaultdict, Counter
from math import hypot

# The exports use independent local origins. Keep each set rigid and away from
# the exterior shell. Thresholds connect the closed scenic sets on foot.
OFFSETS = {'South': 0, 'Court': 175, 'Exhibit': 270, 'Taihe': 0,
           'Residence': 0, 'Hall': 175, 'Oval': 220, 'East': 270}

# scene, player feet, vehicle feet, yaw. Index 2 sits on a permanent work deck.
PADS = {
    'BM': [('South', (1,-11,0), (4,-11,0), 0),
           ('Court', (1,-40,0), (4,-40,0), 0),
           ('Court', (-3.4,-35,24.6), (0,-35,24.6), 0)],
    'WH': [('Residence', (1,-30,0), (4,-30,0), 0),
           ('Hall', (0,-5.483,.026), (0,1.8,0), 0),
           ('Residence', (3.4,21.5,20.8), (0,21.5,20.8), 180)],
    'FC': [('Taihe', (1,-64,0), (4,-64,0), 0),
           ('Taihe', (0,-25,8.13), (3.5,-25,8.13), 0),
           ('Taihe', (-3.4,-24.5,23.5), (0,-24.5,23.5), 0)]
}
# Origin scene, walk-in trigger, destination scene, clear floor, yaw, label, pad.
PASSAGES = {
    'BM': [('South', (0,12.14,1.676), 'Court', (0,-40,0), 0, '大中庭', 1),
           ('Court', (0,-46,0), 'South', (0,9.6,1.676), 180, '正门广场', 0),
           ('Court', (0,-21,0), 'Exhibit', (0,-4.63,0), 0, '罗塞塔石碑展厅', 1),
           ('Exhibit', (0,-6.95,0), 'Court', (0,-25,0), 180, '大中庭', 1)],
    'WH': [('Residence', (0,-26.8,0), 'Hall', (0,-5.483,.036), 0, '中央大厅', 1),
           ('Residence', (0,14.8,3.93), 'Hall', (0,4.2,0), 180, '中央大厅', 1),
           ('Hall', (-5.9,1,.0), 'Oval', (0,-2.72,.024), 0, '椭圆办公室', 1),
           ('Hall', (5.9,1,.0), 'East', (0,-9.55,0), 0, '东厅', 1),
           ('Hall', (0,5.88,.0), 'Residence', (0,18.7,3.93), 0, '北门廊', 0),
           ('Hall', (0,-6.95,.0), 'Residence', (0,-30,0), 180, '南草坪', 0),
           ('Oval', (-2.65,-2.55,.024), 'Hall', (-3.2,.8,0), 90, '中央大厅', 1),
           ('East', (0,-11.55,0), 'Hall', (3.2,.8,0), -90, '中央大厅', 1)],
    'FC': []
}
FILLS = {
    'BM': [('South', u, 7, 9) for u in (-10,0,10)] +
          [('Court', u, v, 9) for u,v in ((0,-32),(-24,-26),(24,-26),(-28,4),(28,4),(0,33))] +
          [('Exhibit', u,v,5.65) for u in (-12,-5,2,10) for v in (-3,4)],
    'WH': [('Residence', u,v,7.1) for u,v in ((-4,-20.5),(4,-20.5),(0,18))] +
          [('Hall', u,v,4.65) for u in (-4,4) for v in (-3,3)] +
          [('East', u,v,5.83) for u in (-3.7,3.7) for v in (-7.6,0,7.6)] +
          [('Oval', u,v,4.65) for u,v in ((-2,1.7),(2,1.7),(0,-2.6))],
    'FC': [('Taihe', u,v,14.2) for u in (-22,-13,-6,0,6,13,22) for v in (-9,1,9)] +
          [('Taihe', u,-19,12.5) for u in (-20,-9,0,9,20)] + [('Taihe', 0,-2,17.8)]
}


def supports(code, rows):
    """Match structural neighbours within a scenic set and eave/foundation tier."""
    by = defaultdict(list)
    result = defaultdict(set)
    for row in rows:
        by[int(row['type_id'][-2:])].append(row)
    def edge(a,b):
        if a['scene'] == b['scene'] and a is not b:
            result[a['stable_id']].add(b['stable_id'])
    def distance(a,b):
        p,q = a['aim_uvh_m'], b['aim_uvh_m']
        return hypot(p[0]-q[0],p[1]-q[1])
    def join(below,above,n=1,forward=False,limit=999):
        for a in (below if forward else above):
            possible = [b for b in (above if forward else below) if a['scene']==b['scene'] and distance(a,b)<=limit]
            for b in sorted(possible,key=lambda b:(distance(a,b),b['stable_id']))[:n]:
                edge(a,b) if forward else edge(b,a)
    if code == 'BM':
        join(by[1]+by[2], by[4], 2)
        join(by[1]+by[2], by[4], forward=True)
        join(by[4], by[5], 8)
        join(by[5], by[6])
        join(by[18], by[15], 2)
        join(by[18], by[16], forward=True)
        join(by[19], by[14]+by[13], limit=5)
        join(by[19], by[15], forward=True, limit=6)
        join(by[16], by[17])
        for rib in by[9]:
            edge(rib, next(x for x in by[8] if x['variant']==rib['variant']))
    elif code == 'WH':
        join(by[1], by[2], 2)
        join(by[1], by[3], 6)
        join(by[5]+by[6], by[7], 8)
        join(by[9], by[8], 2)
        join(by[9], by[22], 3)
        join(by[9], by[22], forward=True)
        join(by[2], by[8], forward=True)
        join(by[15], by[18], limit=1.5)
    else:
        layers = [[x for x in by[1] if abs(x['pos_uvh_m'][2]-i*2.71)<.02] for i in range(3)]
        for i, layer in enumerate(layers):
            if i<2:
                join(layer,layers[i+1])
            rail = [x for x in by[2]+by[3]+by[4] if abs(x['pos_uvh_m'][2]-(i+1)*2.71)<.6]
            join(layer,rail)
        posts = by[7]+by[8]+by[9]
        join(layers[-1],posts)
        join(layers[-1],posts,forward=True)
        for t,kind,roof in ((1,by[7],13),(2,by[8]+by[9],14)):
            blocks = [x for x in by[10] if x['tier']==t]
            beams = [x for x in by[11] if x['tier']==t]
            join(kind,blocks)
            join(kind,blocks,forward=True)
            join(kind,beams,forward=True)
            join(blocks,beams,2)
            join(beams,by[roof],2)
            join(blocks,by[roof],forward=True)
        join(by[9],by[23],6)
        join(by[11],by[27],2)
        join(by[13]+by[14],by[15],2)
        join(by[15],by[16],2)
        join(by[15],by[17])
        join(by[13]+by[14],by[17])
    return {k:sorted(v) for k,v in result.items()}


def support_counts(rows, edges):
    types = {r['stable_id']:r['type_id'] for r in rows}
    return dict(sorted(Counter(f'{types[k]} -> {types[t]}' for k,vs in edges.items() for t in vs).items()))

