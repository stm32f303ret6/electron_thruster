// spacecraft_family.scad
// Real-size (mm) models of the four can spacecraft evaluated in model/ and orbit_sims/
// (the PocketQube is a separate design, see future_work/pocketqube_pic_stages/).
// Sources: orbit_sims/validation_cases/*/inputs/config.yaml,
//          future_work/mission_analysis/WINGED_CANS_SPEC.md.
//
// Flight pose (edge-on "—o—"):
//   +Y  flight direction: orbital velocity and thrust
//   -Y  ram flow relative to the craft = drag direction; the e- beam exhausts this way
//   +Z  zenith: solar-cell faces point up
//    X  wing span (cross-track)
// Ram faces (noses) are aligned at y = 0 so lengths compare directly.
// Open in OpenSCAD and press F5: preview keeps the colours and transparency.
// Toggle SHOW_* below (or in the Customizer) to declutter.

$fn = 96;

GUN_GAP  = 4.7;    // aft gun section [mm]
T_BACK   = 0.21;   // wing backing (polyimide / FR-4)
T_CELL   = 0.24;   // GaAs cell 140 um + coverglass 100 um  -> wing total 0.45 mm
CELL_ARC = 120;    // body-mounted cells: ~1/3 of the circumference, zenith side
BEAM_LEN = 25;     // drawn plume length (illustrative only)
ARROW_Y0 = 40;     // flow arrows start here and point toward -Y
GAP_X    = 40;     // spacing between craft envelopes

SHOW_LABELS = true;
SHOW_FLOW   = true;
SHOW_BEAM   = true;
SHOW_LEGEND = true;
SHOW_FRONT_LABELS = false;   // upright labels readable from +Y (front view: what the flow sees)

// [name, D, L, exposed wing span (both wings), chord, body cells?, line 2, line 3]
CRAFT = [
  ["slender_can",       10.0,  30.0,  0,   0, true,
     "Ø10 × 30 mm · 10 g · 37 mW (body cells)",      "S_ref 1.08 cm² · BC 42 kg/m²"],
  ["can_10x30_winged",  10.0,  30.5, 80,  30, false,
     "span 90 mm · 13.6 g · 164 mW",                 "S_ref 2.93 cm² · BC 21 kg/m²"],
  ["can_15x90_winged",  15.0,  90.0, 40,  80, false,
     "span 55 mm · 32.8 g · 215 mW",                 "S_ref 5.24 cm² · BC 28 kg/m²"],
  ["can_20x120_winged", 20.0, 120.0, 50, 110, false,
     "span 70 mm · 63.3 g · 376 mW",                 "S_ref 9.10 cm² · BC 32 kg/m²"]
];

function width(c) = c[1] + c[3];   // tip-to-tip
function xpos(i)  = i == 0 ? 0
                  : xpos(i-1) + width(CRAFT[i-1])/2 + GAP_X + width(CRAFT[i])/2;
X_MID = xpos(len(CRAFT)-1) / 2;

// ---------------------------------------------------------------- parts
module arrow(len, d=1.0, head=4) {          // along +Z from the origin
    cylinder(d=d, h=len-head);
    translate([0, 0, len-head]) cylinder(d1=3*d, d2=0, h=head);
}

module can_body(D, L) {
    // metal bundle = bare electron collector; nose (ram face) at y=0, aft cap at y=-L
    color("Silver")
        translate([0, -L+GUN_GAP, 0]) rotate([-90, 0, 0]) cylinder(d=D, h=L-GUN_GAP);
    // gun section (cathode + gap) at the aft cap
    color("DimGray")
        translate([0, -L, 0]) rotate([-90, 0, 0]) cylinder(d=D, h=GUN_GAP);
    // emitter die on the aft face
    s = min(4, 0.4*D);
    color("Gold") translate([0, -L-0.1, 0]) cube([s, 0.2, s], center=true);
}

module body_cells(D, L, t=0.3) {
    // 120° arc of cells on the zenith side, over the bay (not the gun section)
    color("MidnightBlue")
        translate([0, -L+GUN_GAP+0.5, 0]) rotate([-90, 0, 0]) rotate([0, 0, 270 - CELL_ARC/2])
            rotate_extrude(angle=CELL_ARC) translate([D/2, 0]) square([t, L-GUN_GAP-1.0]);
}

module one_wing(D, L, half, chord) {
    // +X wing; trailing edge flush with the aft cap, cells on the top (zenith) face
    x0 = D/2 - 0.3;                         // root slightly inside the can wall
    w  = half + 0.3;
    translate([x0, -L, -(T_BACK+T_CELL)/2]) {
        color("Tan") cube([w, chord, T_BACK]);
        color("MidnightBlue") translate([0, 0, T_BACK]) cube([w, chord, T_CELL]);
        color("LightSteelBlue") translate([0, 0, T_BACK+T_CELL]) {   // 10 mm cell grid
            for (y = [10:10:chord-1]) translate([0.3, y-0.15, 0]) cube([w-0.3, 0.3, 0.03]);
            for (x = [10:10:w-1])     translate([x-0.15, 0, 0])   cube([0.3, chord, 0.03]);
        }
    }
}

module beam(D, L) {
    color([1.0, 0.55, 0.1, 0.35])
        translate([0, -L-0.2, 0]) rotate([90, 0, 0])
            cylinder(d1=min(3, 0.3*D), d2=min(3, 0.3*D) + 2*BEAM_LEN*tan(12), h=BEAM_LEN);
}

module flow_arrow(x, y0, len) {              // points toward -Y
    color("DeepSkyBlue") translate([x, y0, 0]) rotate([90, 0, 0]) arrow(len);
}

module label(txt, size=3, bold=false) {
    color("Black") linear_extrude(0.3)
        text(txt, size=size, halign="center", valign="center",
             font=bold ? "Liberation Sans:style=Bold" : "Liberation Sans");
}

// ---------------------------------------------------------------- craft
module craft(c) {
    D = c[1]; L = c[2]; span = c[3]; chord = c[4];
    can_body(D, L);
    if (c[5]) body_cells(D, L);
    if (span > 0) {
        one_wing(D, L, span/2, chord);
        mirror([1, 0, 0]) one_wing(D, L, span/2, chord);
    }
    if (SHOW_BEAM) beam(D, L);
    if (SHOW_FLOW) {
        flow_arrow(0, ARROW_Y0, ARROW_Y0 - 2);                        // onto the ram face
        if (span > 0) for (s = [-1, 1])                               // onto the wing edges
            flow_arrow(s*(D/2 + span/4), ARROW_Y0, ARROW_Y0 - (chord - L) - 2);
    }
    if (SHOW_LABELS) {
        translate([0, ARROW_Y0 + 22, 0]) label(c[0], 4.5, true);
        translate([0, ARROW_Y0 + 15, 0]) label(c[6]);
        translate([0, ARROW_Y0 + 9,  0]) label(c[7]);
    }
    if (SHOW_FRONT_LABELS) {
        zt = -max(D/2, 5) - 8;
        color("Black") translate([0, 1, zt]) rotate([90, 0, 180]) linear_extrude(0.3)
            text(c[0], size=4, halign="center", font="Liberation Sans:style=Bold");
        color("Black") translate([0, 1, zt - 6]) rotate([90, 0, 180]) linear_extrude(0.3)
            text(c[7], size=3, halign="center");
    }
}

// ---------------------------------------------------------------- legend
module legend() {
    x = -60;
    // velocity / thrust (+Y)
    color("ForestGreen") translate([x, -30, 0]) rotate([-90, 0, 0]) arrow(60, 1.6, 7);
    // ram flow = drag (-Y)
    color("DeepSkyBlue") translate([x - 12, 30, 0]) rotate([90, 0, 0]) arrow(60, 1.6, 7);
    // zenith (+Z)
    color("Purple") translate([x - 6, -50, 0]) arrow(30, 1.2, 5);
    // e- beam swatch
    color([1.0, 0.55, 0.1, 0.5]) translate([x - 6, -62, 0]) rotate([90, 0, 0])
        cylinder(d1=2, d2=10, h=18);
    if (SHOW_LABELS) {
        color("Black") linear_extrude(0.3) {
            translate([x - 20, 22])  text("velocity & thrust (+Y)", size=3.2, halign="right");
            translate([x - 20, 15])  text("ram flow = drag (-Y)",   size=3.2, halign="right");
            translate([x - 20, -50]) text("zenith (+Z), cells face up", size=3.2, halign="right");
            translate([x - 20, -72]) text("e- beam exhaust (-Y)",   size=3.2, halign="right");
        }
    }
}

module scale_bar(y) {
    color("Black") {
        translate([0, y, 0]) cube([100, 0.8, 0.3]);
        for (i = [0:10]) translate([10*i - 0.3, y, 0]) cube([0.6, i % 5 == 0 ? 5 : 3, 0.3]);
        linear_extrude(0.3) translate([50, y - 7])
            text("100 mm (everything to scale)", size=3.5, halign="center");
    }
}

// ---------------------------------------------------------------- scene
for (i = [0:len(CRAFT)-1]) translate([xpos(i), 0, 0]) craft(CRAFT[i]);
if (SHOW_LEGEND) legend();
if (SHOW_LABELS) {
    color("Black") linear_extrude(0.3) translate([X_MID, ARROW_Y0 + 40])
        text("Electron-thruster can family: real size, flight pose (wings edge-on to the flow)",
             size=5, halign="center", font="Liberation Sans:style=Bold");
    scale_bar(-120 - BEAM_LEN - 20);
}
