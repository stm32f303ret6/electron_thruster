// winged_can.scad
// The winged can in real size (mm): metal can, two solar wings, electron thruster.
//
//   front of the wings (+Z, away from Earth): solar cells under cover glass
//   back of the wings  (-Z, toward Earth):    bare metal at body potential, collects electrons
//   thruster: the 1.5 mm gun of capstone.emission, inside the aft end of the can
//
// Axes, as in spacecraft_family.scad:
//   +Y flight direction and thrust, nose at y = 0   -Y the beam leaves this way
//   +Z zenith                                        X wing span
//
// Sources
//   can, wings  spacecraft/design/WINGED_CANS_SPEC.md (Ø10 x 90), spacecraft/flights/CAN_20x120.md (Ø20 x 120)
//   thruster    concept/ladder/capstone/2_emission/config.yaml, `geometry`
// Not in any source, chosen for this drawing (marked ASSUMED below):
//   metal sheet thickness, cell layout, ceramic cathode support, wall of the Ø20 can.
//
// Open in OpenSCAD and press F5 (preview keeps the colours). Images, from this folder:
//   openscad -o imgs/winged_can_front.png    --imgsize=2000,1500 --projection=p --camera=3,-50,0,50,0,28,330 -D 'VIEW="front"' --colorscheme=Tomorrow winged_can.scad
//   openscad -o imgs/winged_can_back.png     --imgsize=2000,1500 --projection=p --camera=3,-50,0,50,0,28,330 -D 'VIEW="back"' --colorscheme=Tomorrow winged_can.scad
//   openscad -o imgs/winged_can_thruster.png --imgsize=2000,1500 --projection=o --camera=0,-90.2,0,90,0,-90,71 -D 'VIEW="thruster"' --colorscheme=Tomorrow winged_can.scad

/* [View] */
// front: cells up. back: craft turned over, metal up. thruster: aft end cut open. solid: geometry only, for export
VIEW = "front";        // [front, back, thruster, solid]
CRAFT = "can_10x90";   // [can_10x90, can_20x120]
SHOW_LABELS = true;
SHOW_BEAM   = true;

/* [Hidden] */
BIG = CRAFT == "can_20x120";

// ---------------------------------------------------------------- can
D    = BIG ? 20 : 10;          // outer diameter
L    = BIG ? 120 : 90;         // length, thruster included
WALL = 0.4;                    // capstone.emission; ASSUMED the same on the Ø20 can

// ---------------------------------------------------------------- wings
W_EXP  = BIG ? 60 : 66.67/2;   // exposed span of ONE wing
CHORD  = L;                    // trailing edge flush with the aft face
T_WING = 0.45;                 // total thickness
T_GLASS = 0.10;                // cover glass
T_CELL  = 0.14;                // triple-junction GaAs cell
T_METAL = 0.05;                // bare metal back; ASSUMED, taken out of the 0.21 mm backing
T_INSUL = T_WING - T_GLASS - T_CELL - T_METAL;   // polyimide between cells and metal
PACKING = 0.90;                // cell area / wing area, as in the power budget
NX = round(W_EXP/16);          // cells along the span   ASSUMED layout
NY = round(CHORD/22);          // cells along the chord  ASSUMED layout

// ---------------------------------------------------------------- thruster (both cans)
LID      = 0.4;                // lid thickness
GAP      = 1.5;                // cathode face to lid
FLOOR    = 0.4;                // floor thickness
D_HOLE   = 4.0;                // exit hole in the lid
D_CATH   = 3.0;                // cathode
D_EMIT   = 1.0;                // part of the cathode that emits
CLEAR    = 0.3;                // cathode to floor, radial
T_CERAM  = 1.0;                // ceramic support behind the cathode; ASSUMED
GUN_LEN  = LID + GAP + FLOOR;

BEAM_LEN = 25;                 // drawn length; spread is illustrative
BEAM_DEG = 8;

$fn = 120;
CUT  = VIEW == "thruster";
DRAW = VIEW != "solid";

C_BODY  = [0.80, 0.81, 0.83];
C_GUN   = [0.42, 0.45, 0.50];  // the thruster section: same metal and voltage as the can, tinted to show its size
C_METAL = [0.70, 0.72, 0.75];
C_INSUL = [0.80, 0.62, 0.25];
C_CELL  = [0.09, 0.13, 0.38];
C_GLASS = [0.14, 0.22, 0.55];
C_CATH  = [0.12, 0.35, 0.60];
C_EMIT  = [1.00, 0.55, 0.05];
C_CERAM = [0.97, 0.96, 0.90];
C_BEAM  = [0.20, 0.55, 0.95, 0.30];
C_INK   = [0.10, 0.10, 0.10];

// ---------------------------------------------------------------- helpers
// 2D profile (r, distance forward of the aft face) -> solid of revolution on the can axis.
// The thruster view keeps the half x > 0 of the last CUT_LEN millimetres.
CUT_LEN = 6;
module revolve() {
    translate([0, -L, 0]) rotate([-90, 0, 0])
        if (CUT) rotate([0, 0, -90]) rotate_extrude(angle=180)
            intersection() { union() children(); square([D, CUT_LEN]); }
        else rotate_extrude() children();
}
module ring(r0, r1, s0, s1) { translate([r0, s0]) square([r1-r0, s1-s0]); }

// ---------------------------------------------------------------- parts
module can() {
    R = D/2;
    color(C_BODY) revolve() {
        ring(R-WALL, R, GUN_LEN, L);                       // side wall
        ring(0, R, L-WALL, L);                             // nose cap
    }
    color(C_GUN) revolve() {
        ring(R-WALL, R, 0, GUN_LEN);                       // side wall around the thruster
        ring(D_HOLE/2, R, 0, LID);                         // lid with the exit hole
        ring(D_CATH/2+CLEAR, R, LID+GAP, GUN_LEN);         // floor around the cathode
    }
}

module thruster() {
    color(C_CATH)  revolve() ring(0, D_CATH/2, LID+GAP, GUN_LEN);
    color(C_EMIT)  revolve() ring(0, D_EMIT/2, LID+GAP-0.03, LID+GAP);
    color(C_CERAM) revolve() ring(0, D_CATH/2+CLEAR+1, GUN_LEN, GUN_LEN+T_CERAM);
}

px = W_EXP/NX;
py = CHORD/NY;
// gap between cells that gives the packing factor: (px-g)(py-g) = PACKING px py
g  = ((px+py) - sqrt(pow(px+py, 2) - 4*(1-PACKING)*px*py)) / 2;

module each_cell() {
    for (i = [0:NX-1], j = [0:NY-1])
        translate([D/2 + i*px + g/2, -L + j*py + g/2, 0]) children();
}

module wing() {                                            // the +X wing
    z0 = -T_WING/2;
    z1 = z0 + T_METAL;
    z2 = z1 + T_INSUL;
    z3 = z2 + T_CELL;
    root = D/2 - WALL/2;                                   // the sheets end inside the can wall
    w = D/2 + W_EXP - root;
    color(C_METAL) translate([root, -L, z0]) cube([w, CHORD, T_METAL]);
    color(C_INSUL) translate([root, -L, z1]) cube([w, CHORD, T_INSUL]);
    color(C_CELL)  each_cell() translate([0, 0, z2]) cube([px-g, py-g, T_CELL]);
    color(C_GLASS) each_cell() translate([0, 0, z3]) cube([px-g, py-g, T_GLASS]);
    if (DRAW) color([0.75, 0.78, 0.85]) each_cell() translate([0, 0, z3+T_GLASS]) {   // grid lines, drawn on the glass
        n = floor((py-g)/2);
        for (k = [1:n-1]) translate([0.6, k*(py-g)/n-0.05, 0]) cube([px-g-1.2, 0.1, 0.03]);
        translate([(px-g)/2-0.25, 0.6, 0]) cube([0.5, py-g-1.2, 0.04]);
    }
}

module beam() {
    len = CUT ? 5 : BEAM_LEN;
    color(C_BEAM) translate([0, -L+LID+GAP-0.05, 0]) rotate([90, 0, 0])
        cylinder(d1=D_EMIT, d2=D_EMIT+2*(len+LID+GAP)*tan(BEAM_DEG), h=len+LID+GAP);
}

// ---------------------------------------------------------------- dimensions and labels (2D, then placed)
module seg(a, b, w) { hull() { translate(a) circle(d=w, $fn=12); translate(b) circle(d=w, $fn=12); } }

module txt(p, s, h, ha="center", bold=false) {
    translate(p) text(s, size=h, halign=ha, valign="center",
                      font=bold ? "Liberation Sans:style=Bold" : "Liberation Sans");
}

module head(p, ang, h) { translate(p) rotate(ang) polygon([[0, 0], [-h, 0.32*h], [-h, -0.32*h]]); }

// dimension between a and b, drawn at offset o, text at offset t from the middle of the line
module dim(a, b, o, s, h, t, ha="center") {
    a1 = a+o; b1 = b+o; w = 0.09*h;
    ang = atan2(b[1]-a[1], b[0]-a[0]);
    seg(a, a1 + 0.5*h*o/norm(o), w);
    seg(b, b1 + 0.5*h*o/norm(o), w);
    seg(a1, b1, w);
    head(b1, ang, 0.8*h);
    head(a1, ang+180, 0.8*h);
    txt((a1+b1)/2 + t, s, h, ha);
}

module note(p, q, s, h, ha="left") {                       // leader from the part p to the text at q
    seg(p, q, 0.09*h);
    translate(p) circle(d=0.5*h, $fn=24);
    txt(q + [ha == "left" ? 0.5*h : -0.5*h, 0], s, h, ha);
}

// Labels of the whole craft, in the wing plane, read from above.
module craft_labels(face) {
    h = BIG ? 5 : 3.6;
    tip = D/2 + W_EXP;
    o = D/2 + 4;
    color(C_INK) translate([0, 0, T_WING/2 + 0.05]) linear_extrude(0.05) {
        dim([-tip, 0], [tip, 0], [0, o+3*h], str(round(20*tip)/10, " mm tip to tip"), h, [0, 1.2*h]);
        dim([D/2, 0], [tip, 0], [0, o], str(round(10*W_EXP)/10, " mm"), h, [0, 1.1*h]);
        dim([-D/2, 0], [D/2, 0], [0, o], str("can Ø", D, " mm"), h, [-D/2-0.8*h, 0], "right");
        dim([tip, -L], [tip, 0], [8, 0], str(L, " mm"), h, [0.8*h, 0], "left");
        note([-tip+8, -L+8], [-tip+4, -L-9], "", h);
        txt([-tip+4, -L-9-0.9*h], face, h);
        note([D_HOLE/2, -L-0.5], [D/2+7, -L-11], str("thruster Ø", D, " x ", GUN_LEN, " mm"), h);
        txt([D/2+7+0.5*h, -L-11-1.5*h], str("exit hole Ø", D_HOLE, " mm"), h, "left");
    }
}

// Labels of the cut thruster, in the plane x = 0. Local x points aft (0 = aft face), local y is up.
module thruster_labels() {
    R = D/2; h = 0.62; f = LID+GAP; xl = -CUT_LEN-0.8;
    color(C_INK) translate([-0.05, -L, 0]) rotate([90, 0, -90]) linear_extrude(0.02) {
        dim([-f, R], [-LID, R], [0, 1.0], str(GAP, " mm gap"), h, [0, 1.3*h]);
        dim([-GUN_LEN, -R], [0, -R], [0, -1.0], str("thruster ", GUN_LEN, " mm"), h, [0, -1.4*h]);
        dim([0, -D_HOLE/2], [0, D_HOLE/2], [5.4, 0], str("exit hole Ø", D_HOLE, " mm"), h, [0.5, 0], "left");
        dim([0, -R], [0, R], [12.6, 0], str("can Ø", D, " mm"), h, [0.5, 0], "left");
        note([-GUN_LEN+0.2, 1.2], [xl, 2.2], str("cathode Ø", D_CATH, " mm"), h, "right");
        note([-f, 0], [xl, 0], str("emitting spot Ø", D_EMIT, " mm"), h, "right");
        note([-GUN_LEN-0.6, -1.6], [xl, -2.6], "ceramic support (assumed)", h, "right");
        note([-LID/2, 3.6], [1.4, R+1.2], str("lid ", LID, " mm, at body potential"), h);
        txt([2.7, 0], "electron beam", 0.75*h);
    }
}

// ---------------------------------------------------------------- scene
rotate([0, VIEW == "back" ? 180 : 0, 0]) {
    can();
    thruster();
    if (!CUT) { wing(); mirror([1, 0, 0]) wing(); }
}
if (DRAW && SHOW_LABELS) {
    if (CUT) thruster_labels();
    else craft_labels(VIEW == "back" ? "bare metal (back)" : "solar cells (front)");
}
if (DRAW && SHOW_BEAM) beam();                             // last: transparent

echo(str(CRAFT, ": tip to tip ", D+2*W_EXP, " mm, wings ", 2*W_EXP*CHORD/100, " cm2, cells ",
         2*NX*NY*(px-g)*(py-g)/100, " cm2 (", 2*NX*NY, " of ", px-g, " x ", py-g, " mm), thruster ", GUN_LEN, " mm long"));
