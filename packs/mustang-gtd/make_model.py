"""Makes the GTD's model folder from your own games' files (they're converted game files, so they aren't
committed):

    python packs\\mustang-gtd\\make_model.py <FH6 car folder> <game Mount folder> <material map .csv> [<FH6 Content folder>]

The FH6 car folder is FOR_MustangGTD_25 as extracted from FH6 (Scene\\..., Textures\\...); the material map is
FH6-to-FH2-material-map.csv; FH6's Content folder (its install's) gives the textures the grilles' and tail lamps' maps
are made from (texture_maps(); without it they're the 2015 car's). Each FH6 model is converted by tools\\fh6_model.py
(no ForzaTech Studio step) and takes the place of one of the 2015 Mustang GT's models, which the 2015 car's carbin names (PARTS):

- Where both cars have a model of the same name, the GTD's replaces the 2015 car's; the brakes, control arms and
  wheel by their place (FH6 numbers them differently).
- The GTD keeps some things in models the 2015 car hasn't got, so they're merged into a 2015 model that is drawn
  where they belong: a showroom LOD (__SLOD) into its model; the grille into the front side-marker housings (the
  GTD's are part of its bumper); the mirror heads (on bones of their own, which go to the door bones) into the
  mirror bases; the lamp lenses into their lamps; the steering wheel into the dash; the pedals into the floor;
  the rear seats into the parcel shelf; the seat belt into the seat.
- 2015 models the GTD hasn't got are hidden: the 5.0 fender badges, the fog lamps, the rear side-marker
  housings, the trunk liner's showroom LOD, the door speakers and the right door card (the GTD's door card model
  has both).
- The exhaust is skinned in FH6 (its tips are on bones of their own, which the 2015 skeleton hasn't got); it's drawn
  whole as it rests.
- Left as the 2015 car's: the undercarriage, the race bumper and wing (upgrades), the skeleton. Not used: the
  GTD's liveries, plate, suspension, race pillar trim and proxy model.
- Where the body sits: as in FH6. Its wheel arches' middles are within a centimetre of the 2015 car's hubs, and its
  sills are at the 2015 car's height. (The GTD's hub bones aren't at its wheels' centres: 9 and 16 cm off in
  z, so they're no guide.)
- AO maps: the 2015 car's models share them as the GTD's do, and every model sharing one is now the GTD's, so they
  are the GTD's maps (AO), levelled to the 2015 car's (level(): FH2's carry far more occlusion than FH6's). The
  brakes have none of their own in the GTD, so they read the 2015 car's at a white place (--ao-at).
- The interior LOD (seen through the windows from further off), and the far LODs of the GTD's steering wheel and
  seats, have the 2015 car's own interior LOD material (INTERIOR_LOD), whose maps are made the GTD's (LOD_MAPS):
  its DIFF and LITE scaled up to the 2015 car's 512 x 512, and no gloss (the GTD has no gloss map; the 2015 car's
  is nearly all 0). FH6 draws most of the GTD's LOD shell from one dark patch of its map, shaded by vertex colours
  that FH2's layout hasn't got.
- Brakes: the rotors are FH2's drilled carbon ceramic with their faces unwrapped round the disc (ROTOR, POLAR: FH6
  maps them flat, and FH2's rotor shader came out as a bright mirror); the rear calipers' black painted metal is
  black paint (CALIPER_R).
- Calipers: moved to be where they are on the FH6 car relative to their rotors (each car's carbin places them on
  its own; caliper_move()).
- Glass: each pane has the 2015 car's own glass (GLASS; the map's stand-ins weren't drawn); the rear window's heater
  lines repeat as stock cars' do (DEFROST).
- Grilles and vents see-through as in FH6, their patterns scaled to FH6's: the hood's (and its liner's) FH2's faint
  round grille (HOOD_VENTS); the fenders', skirts', rear insert's and front grille's a black honeycomb of FH6's own
  (SIDE_VENTS, REAR_INSERT, FRONT_GRILLE, GRILLE_MAPS).
- Tail lamps: a stock lamp with FH6's soft glow mask for the bars (TAIL).
- Locators (Locators.xml): the 2015 car's, but the exhaust ones (where the backfire shows) the GTD's (LOCATORS),
  and the paddle shifters' added, on the GTD's paddles (PADDLES): the driver shifts with the paddles, as the GTD's
  drivetrain is a paddle-shift one (fh6specs.py gives it FH6's shift system).
- Materials: the badge label (FH6 label_ch1) would get a stand-in with a texture of symbols, so it's plain
  aluminium; the grille's (detail_ch1) has only template stand-ins in the map, so it's the grille material the
  hood's vents have; FH6's painted metal is black everywhere but the brakes and wheel (the colour in its MatIs),
  and the map's stand-in for it isn't (it came out red whatever the car's colour), so it's black paint (PAINTED,
  every model but the library's); the mirror caps' secondary paint is car paint, on the mirrors' paint zone (MIRROR);
  alcantara (alcantara_ch1, all of whose stand-ins in the map are templates) is suede; the wheel has the 2015
  wheel's materials (WHEEL); the wing's secondary paint is black paint (WING).
- Lamps: fh6_model.py gives their emitters the lights FH6 does and their red and amber lenses FH2's red and amber
  glass; the high brake light's lens, smoked in FH6 over a red lamp, is red glass (CHMSL).
- Cabin: its models' materials are FH2's interior ones (fh6_model.py --interior), as stock interiors' are; its
  plastic and leather are FH2's low-gloss black ones and its gunmetal FH2's gunmetal (CABIN); the vents' clear covers
  aren't drawn and the speaker grilles are FH2's speaker material (VENTS, TWEETERS, DOOR_SPEAKERS).
- Steering wheel icons (WHEEL_LABELS, SYMBOL_MAPS): FH6's labels aren't drawn as a rule (EVERY), but the wheel's
  buttons' icons and its embossed marks (the paddles' - and +) are the 2015 car's backlit and embossed symbol
  materials, their symbol sheets made the GTD's, the icons backlit blue at night as FH6 has them (WHEEL_BACKLIGHT).
- Steering wheel badge: FH6's plain pony in black chrome (WHEEL_BADGE), not the 2015 car's round badge.
- Dash displays (DASH_PAGE): FH2 draws a car's displays from a page of its own (UI/<car>.xaml); the GTD's screen
  mesh, one for the cluster and centre screen together, shows two parts of it, so it has a page of its own laid
  out to them (dash.xaml here): a bar tachometer, the gear and the speed on the cluster, the 2015 car's Track Apps
  accelerometer on the centre screen. The 2015 car's page put that accelerometer across both. FH2's display fonts
  have only digits and the gears' letters, so the cluster's words are a texture made here (DASH_LABELS).

A model that doesn't convert is reported at the end and left out: the 2015 car's stays.
"""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', 'tools'))
OUT = os.path.join(HERE, 'model')
BASE = 'FOR_MustangGT_15'
E, I, L = 'Scene/Exterior/', 'Scene/Interior/', 'Scene/_library/Scene/'
X2, I2, L2 = 'scene/Exterior/', 'scene/interior/', 'scene/_library/Scene/'
LABEL = ['--material', '_fmnext/label/label_ch1.materialbin=basematerials/aluminum_satin.materialbin',
         '--material', '_fmnext/carbonfiber/carbonfiber_livery.materialbin=basematerials/carbonfiber_001.materialbin']
PAINTED = ['--material', '_fmnext/paint/paintedmetal.materialbin=basematerials/blkpaint.materialbin']
MIRROR = ['--material', '_fmnext/carpaint_default/carpaint_secondary.materialbin=basematerials/carpaint.materialbin']
# the high brake light's lens: smoked in FH6 over a red lamp, and FH2's plain lamp material is white, so it's red glass
CHMSL = ['--material', '@gls_colored=basematerials/gls_red.materialbin']
GRILLE = ['--material', '_fmnext/detail/detail_ch1.materialbin=basematerials/grilleplasticfilled_005.materialbin']
# the wheel's as the 2015 car's wheel has them: wheel paint (which the game's rim colours work on), machined lug
# nuts, the stock blur
WHEEL = ['--material', '_fmnext/wheel/wheelpaint.materialbin=wheelmaterials/metalicpaint_midgrey.materialbin',
         '--material', '_fmnext/paint/paintedmetal.materialbin=wheelmaterials/aluminum_machined_semigloss.materialbin',
         '--material', '_fmnext/specialcase/wheelblur_lip.materialbin=specificuse/wheel_blur.materialbin']
# the interior LOD (what's seen through the windows from further off; the GTD's steering wheel and seats have far
# LODs of their own that read it too): the 2015 car's own material, which reads its LOD maps; those are made the
# GTD's (LOD_MAPS)
INTERIOR_LOD = ['--material', '@ID1_interiorLOD1=base:interior_LOD1', '--material', '@ID16_interiorLOD1=base:interior_LOD1']
# the wing's secondary paint: the 2015 car's carbin gives the wing no secondary paint zone (it came out navy); the
# GTD's wing is black
WING = ['--material', '_fmnext/carpaint_default/carpaint_secondary.materialbin=basematerials/blkpaint.materialbin']
# the exhaust's gunmetal: the map's stand-in for the CH1 one has no stock model to come from, and its first pick for
# the plain one is embossed bumper-frame steel
EXHAUST = ['--material', '_fmnext/metal/gunmetal_ch1.materialbin=basematerials/gunmetal_rgh_001.materialbin',
           '--material', '_fmnext/metal/gunmetal.materialbin=basematerials/gunmetal_rgh_001.materialbin']
# the rotors: the GTD's are drilled carbon ceramic, so FH2's drilled carbon ceramic face and carbon ceramic edge, and
# the bell gunmetal (as the exhaust's). FH2's rotor textures are laid out round the disc, so the face is unwrapped so
# (fh6_model.py polar; POLAR) as LaFerrari's front rotor has it (a ring of about the same size): 10.5 repeats a turn
# (made 11, a whole number, so that the cut doesn't show), v from -0.107 at the inner edge to 0.901 at the outer
ROTOR_FACE = 'brakes/rotor_drilledcarbonceramic_001.materialbin'
POLAR = (ROTOR_FACE, 11, -0.107, 0.901)
ROTOR = ['--material', '_fmnext/brake/brakerotor_ch1.materialbin=' + ROTOR_FACE,
         '--material', '_fmnext/brake/rotoredge_ch1.materialbin=brakes/rotor_edgecarbonceramic_001.materialbin',
         '--material', '_fmnext/metal/gunmetal.materialbin=basematerials/gunmetal_rgh_001.materialbin', '@polar']
# the rear calipers' second painted metal (round the hub) is black in FH6; the map's stand-in for painted metal is
# red (right for the calipers themselves)
CALIPER_R = ['--material', '@ID02_paintedmetal=basematerials/blkpaint.materialbin']
# where the calipers are drawn: each car's carbin places them apart from their rotors, the 2015 car's rear ones 14 cm
# behind the hub and turned 15 degrees, the GTD's at the hub (its rear models have the caliper where it goes), and
# FH6 mirrors its right-side ones where FH2 doesn't; so each caliper is moved (fh6_model.py place) to be where it is
# on the FH6 car, relative to its rotor (caliper_move())
# glass: the 2015 car's own glass for each pane (FH2's window shader wants its MatIs' switch 0xf2fdfe8e set, and the
# panes seen from inside the interior glass materials); the stand-ins the map gives weren't drawn
GLASS = {'glassF_a': '@ID22_glass_windshield=base:windowfront', 'glassR_a': '@ID22_glass_window_side=base:windowfront',
         'glassFInt_a': '@ID22_glass_windshield=base:windowfront', 'glassRInt_a': '@ID22_glass_window_side=base:windowfront'}
# the rear window's heater lines: FH6 maps a picture of them over the whole window, FH2's stand-in (defrostlines_001)
# is one line to repeat, which the R8's rear window (where the map's stand-in comes from) does 33 and 32 times a
# metre (lines about 3 cm apart); as FH6 maps it, the one line was a wide band across the window
DEFROST = ['@density:basematerials/defrostlines_001.materialbin|0|33|32']
# grilles and vents, see-through as FH6 has them (the map's stand-ins are FH2's "filled" grilles, solid). FH6 tiles
# its grille patterns in the material (FH6_TILE_U/V); FH2 has it in the UVs (--tile), times what fits a stand-in's
# pattern to FH6's. FH2 blends a grille's opacity rather than cutting it (its shader writes the opacity map's value as
# the alpha), so a library pattern, its small mips averaged to mostly holes, comes out faint from any way off: right
# for the hood's vents, which FH6 shows all but open (HOOD_VENTS), not for the rest, which FH6 shows as black mesh.
# Those are the 2015 car's alpha plastic (plastic_embossed_alpha, on its engine, which the GTD's takes the place of; its
# own opacity, normal and AO maps, nothing else's) with those maps made a honeycomb (GRILLE_MAPS): FH6's own
# (ptn_grillhexagonmip_001), its small mips made more solid, so that from further off it shows as a dark mesh; FH6's
# tiling as it is, the front grille's picture's hexagons 9.69 x 11.41 times finer than a tile
ALPHA_PLASTIC = 'base:plastic_embossed_alpha'


def alpha_grille(name, fu=1, fv=1):
    """Options for one grille MatI (by FH6 name): the alpha plastic, FH6's tiling times (fu, fv), and FH2's grille
    colour (DiffuseColorGroupColorParam: the library's grilles have 0.007, the 2015 car's engine plastic 0.067, which
    showed tan in the sun; FH6's grilles are black)."""
    return ['--material', f'@{name}={ALPHA_PLASTIC}', '--tile', f'{name}={fu},{fv}',
            '--param', f'{name}=DiffuseColorGroupColorParam:0.007,0.007,0.007,0.0']


# the hood's vents and its liner: FH6 shows them all but open (its fine round holes, dark): FH2's round grille at FH6's
# hole size, which comes out faint as FH6's does (x 1.414: its pattern has half as many holes to a tile, larger)
HOOD_VENTS = ['--material', '@ID26_grille=basematerials/grillplastic_012.materialbin', '--tile', 'ID26_grille=1.414,1.414']
SIDE_VENTS = alpha_grille('PaintedMetal_ID26')
REAR_INSERT = alpha_grille('PaintedMetal_ID26|bumperrcustom_alpha_a')
FRONT_GRILLE = alpha_grille('Plastic_ID70', 9.69, 11.41) + alpha_grille('grille_ID71', 9.69, 11.41)
# the 2015 car's files made the grilles' (FH6's texture to make each from, or a flat value), and the tail lamps'
GRILLE_MAPS = [('doorTags_002_OPAC', 'grilles/swatches/ptn_grillhexagonmip_001_alpha'), ('doorTags_002_NRML', (128, 128, 255)),
               ('doorTags_002_LCAO', (255, 255, 255))]
# the tail lamps' bars: FH6 lights them through two masks on their UVs, a gradient turned 90 degrees times a soft
# square; FH2's plain lamp material has the gradient alone, unturned, so the bars came out as flat red blocks. So
# they're the 2015 car's own tail lamp (LBKTAIL: tail and brake, its glow map lbk_MUSGT_001_LITE, read through the
# same UVs), its glow map made FH6's two masks together (TAIL_MAP), twice as bright as the 2015 car's (8; FH6's bars
# show a bright, even orange-red)
TAIL = ['--material', '@lights_smooth_CH1=base:LBKTAIL', '--param', 'lights_smooth_CH1=EmissiveType_floatVal:8.0']
TAIL_MAP = ('lbk_MUSGT_001_LITE', 'gradient_002_mask_09b99ccb', 'illumination_101_mask_7a193aa2')
# the car's locators (Locators.xml, read from the car's zip): the 2015 car's, but these the GTD's, from FH6's (in the
# same car space as the converted models): the exhaust ones are where the backfire's flames come out, and the 2015
# car's are at its own tips, 22 cm further out and 13 cm further forward
LOCATORS = ['carLocator_Exhaust_001', 'carLocator_Exhaust_002']
# the paddle shifters' locators, which every stock car with paddle shifting (its drivetrain's ShiftSystemID 2: the
# GTD's in FH6, which fh6specs.py gives its drivetrain) has, for where the driver's hand goes to shift; the 2015 car
# shifts with a stick and hasn't got them, and FH6's GTD has its paddles on bones of their own instead. So they're
# made from those bones (in its steering wheel model): up on the right paddle, down on the left (as stock cars
# have them), on its face away from the driver, seven eighths of the way up (stock cars' are near the top), not
# turned, with the GUIDs stock cars' have
PADDLES = {'paddleShiftUp': ('bonePaddleShifterR', '9b600968-dcc8-4288-9aa6-7c7c2d5a3b0b'),
           'paddleShiftDown': ('bonePaddleShifterL', 'e46baad6-ad1d-441e-9846-cbed53df91ad')}
PADDLE_MODEL = 'Scene/Interior/Dash/steeringWheel_a.modelbin'
# the cabin's vents: FH6 covers their openings with clear glass (its MatI is plain, the library's glass), whose
# stand-in was a lit bulb's glass, so the black slats behind showed as glowing beige: not drawn. The dash top's
# speaker (FH6's detail material, a perforation pattern) had the map's chrome ridges: FH2's speaker material.
# the cabin's plastic and leather (FH6's plastic and leather, all of its 52 MatIs of them dark and matte): the map's
# stand-ins are FH2's medium-gloss black ones, which at the glancing angles the A-pillars, dash top and door tops are
# seen at from the seat reflect the sunlit scene and come out light tan in the sun. FH2's low-gloss ones (the same
# black; gloss 0.15 and 0.10 for 0.41) are what stock pillar trims use most and the 2015 car's dash and pillars have
CABIN = ['--material', '_fmnext/plastic/plastic.materialbin=interiorengine/blkplastic_lgl.materialbin',
         '--material', '_fmnext/leather/leather.materialbin=interiorengine/blkleather_lgl.materialbin',
         # its gunmetal (the door pulls' and others) as the exhaust's and brakes' (EXHAUST), not the map's
         # embossed bumper-frame steel
         '--material', '_fmnext/metal/gunmetal.materialbin=basematerials/gunmetal_rgh_001.materialbin']
# the doors' speakers: FH6's are a near-black perforated metal grille (detail_metallic, speaker_151, 0.03 and 0.008)
# under a near-black circles detail (0.005); the map's stand-ins, a bright keyhole-pattern metal and chrome ridges,
# came out as a big pale disc at the front of each door. FH2's speaker material, as the tweeters'
DOOR_SPEAKERS = ['--material', '@ID07_Detail_CH1=interiorengine/speaker_plastic_001.materialbin',
                 '--material', '@ID07_Detail_CH1|doorcardrf_a=interiorengine/speaker_plastic_001.materialbin',
                 '--material', '@ID08_Detail_CH1=interiorengine/speaker_plastic_001.materialbin']
VENTS = ['--material', '@ID30_chrome|vents_a=-', '--material', '@ID09_Detail_CH1=interiorengine/speaker_plastic_001.materialbin']
# the A-pillars' tweeters, the same (FH6 tiles a perforation 45 times; the chrome ridges came out as a grey weave)
TWEETERS = ['--material', '@ID03_Detail_CH1=interiorengine/speaker_plastic_001.materialbin']
# the steering wheel's icons: FH6 draws its buttons' icons from the GTD's symbol sheet (ID11_Label_CH1_blue) and the
# paddles' - and + (and a mark by the badge) from its embossed sheet (ID06_Label_CH1); label materials aren't drawn
# as a rule (EVERY: the map's stand-ins read other cars' sheets). FH2 can't be given new texture paths (MatIs), so
# they're the 2015 car's own: its wheel's backlit symbols (int_symbols_emissive, the car's int_symbols shader: the
# sheet's red is the icon) and its embossed leather (ch1_leather: an opacity and a normal map), with those sheets
# made the GTD's (SYMBOL_MAPS). Both read the first UV set unscaled, as FH6's labels do. Only GTD models read
# those sheets in the pack.
WHEEL_LABELS = ['--material', '@ID11_Label_CH1_blue=base:int_symbols_emissive|steeringWheel_a',
                '--material', '@ID06_Label_CH1=base:ch1_leather']
# the steering wheel's badge: FH6's is a plain running pony (mustang_014: FH6's library's name for FH2's for_badge_014,
# the same pony a little taller, placed alike), near black (0.0027) and embossed at its edge; the map's stand-in
# (EVERY) is the 2015 car's round badge. FH2's library has no material of that pony; the 1969 Boss 302's door card
# has one (its MatI chrome_alpha_badge: interior chrome, for_badge_014's opacity, normal and AO), so it's that, its
# chrome's reflectance (F0aVector4, F0bVector4; 0.55 and 0.91 in the material) made a black chrome's
WHEEL_BADGE = ['--material', '@ID05_MFR_Badge_CH1=stock:FOR_MustangBoss302_69:doorCardLF_a:chrome_alpha_badge',
               '--param', 'ID05_MFR_Badge_CH1=F0aVector4:0.04,0.04,0.04,1.0',
               '--param', 'ID05_MFR_Badge_CH1=F0bVector4:0.04,0.04,0.04,1.0']
# (the 2015 car's file, its block format, the GTD's sheet in the FH6 car's Textures/symbols): the backlit icons'
# sheet (BC1: the GTD's colours over its alpha, clear below half), the embossed opacity (BC4) and normal map (BC5)
# their backlight at night: the 2015 car's symbol material lights them red (its IlluminationColorColorParam default,
# which the wheel's MatI doesn't set), FH6 lights the GTD's blue (its label MatI's colour, 0x21ec1e4d). Only the wheel's
# icons use that material in the pack, so its default is made FH6's: (the material file in the car's zip, the FH6
# model, its MatI, the colour's parameter)
WHEEL_BACKLIGHT = ('INT_symbols_emissive.materialbin', 'Scene/Interior/Dash/steeringWheel_a.modelbin',
                   'ID11_Label_CH1_blue', 0x21ec1e4d)
SYMBOL_MAPS = [('symbols_001_DIFF', 'bc1', 'symbols_BaseColorAlpha'),
               ('symbols_002_OPAC', 'bc4', 'Symbols_Embossed_Alpha'),
               ('symbols_002_NRML', 'bc5', 'Symbols_Embossed_NRML')]
# the dash displays' page (into OUT as the base car's, UI/<base>.xaml; the pack renames it as the rest)
DASH_PAGE = 'dash.xaml'
# its words: FH2's display fonts have digits and the gears' letters only (P R N D came out, the rest as boxes; stock
# pages have every word in a picture), so they're a texture of their own (UI/Textures/<base>_<DASH_LABEL_TEXTURE>,
# made in the format of the base car's MFD texture, at its size, stretched over the cluster as DASH_LABEL_BOX: x, y,
# width, height on the page): (text, x, y, size, colour, bold, which end is at x) in the page's pixels, y the top
DASH_LABELS = [('MPH', 530, 272, 26, '#8C96A2', False, 'r'),
               ('TRACK', 746, 188, 40, '#F26B1D', True, 'l'),
               ('DRIVE MODE', 746, 240, 20, '#8C96A2', False, 'l'),
               ('ODO', 300, 342, 20, '#8C96A2', False, 'l'),
               ('TRIP', 716, 342, 20, '#8C96A2', False, 'l')]
DASH_LABEL_BOX = (249, 18, 778, 377)
DASH_LABEL_TEXTURE = 'Cluster'
# for every model: FH6 materials whose stand-ins in the map are all templates; the maker's badge, whose stand-in in
# the map is BMW's (it was on the wheels' centres and the steering wheel), is the 2015 wheel's Ford one
# FH6's label decals (switch icons, stickers, the engine's labels) aren't drawn: the map's stand-ins are a sheet of
# symbols and a Nissan badge (the bumpers' badges, which are letters, are aluminium: LABEL)
EVERY = ['--material', '_fmnext/fabric/alcantara_ch1.materialbin=interiorengine/suede_001.materialbin',
         '--material', '_fmnext/badge/mfr_badge_ch1.materialbin=badges/for_badge_005.materialbin',
         '--material', '_fmnext/label/label_ch1.materialbin=-', '--material', '_fmnext/label/label_metallic_ch1.materialbin=-']

# the 2015 car's model, the GTD models made into it, options
PARTS = [
    (X2 + 'Hood/hood_a', [E + 'Hood/hood_a'], HOOD_VENTS),
    (X2 + 'Chassis/exhaust_a', [E + 'Chassis/exhaust_a'], EXHAUST),
    (X2 + 'Hood/hoodLiner_a', [E + 'Hood/hoodLiner_a'], HOOD_VENTS),
    (X2 + 'Hood/hoodLiner_a__SLOD', [E + 'Hood/hoodLiner_a__SLOD'], HOOD_VENTS),
    (X2 + 'Fenders/fenders_a', [E + 'Fenders/fenders_a'], SIDE_VENTS),
    (X2 + 'Doors/doorLF_a', [E + 'Doors/doorLF_a'], []),
    (X2 + 'Doors/doorHandleLF_a', [E + 'Doors/doorHandleLF_a'], []),
    (X2 + 'Doors/doorJambLF_a', [E + 'Doors/doorJambLF_a'], []),
    (X2 + 'Doors/doorJambLF_a__SLOD', [E + 'Doors/doorJambLF_a__SLOD'], []),
    (X2 + 'Doors/mirrorBaseL_a', [E + 'Doors/mirrorBaseL_a', E + 'Doors/wingMirrorL_a', E + 'Doors/wingMirrorR_a'], MIRROR),
    (X2 + 'SideSkirts/skirtL_a', [E + 'SideSkirts/skirtL_a'], SIDE_VENTS),
    (X2 + 'Platform/body_a', [E + 'Platform/body_a'], []),
    (X2 + 'Platform/doorSill_a', [E + 'Platform/doorSill_a', E + 'Platform/doorSill_a__SLOD'], []),
    (X2 + 'BumperF/bumperF_a', [E + 'BumperF/bumperF_a'], LABEL),
    (X2 + 'BumperF/bumperFSideMarkers_a', [E + 'BumperF/grille_a', E + 'BumperF/grille_a__SLOD'], GRILLE + FRONT_GRILLE),
    (X2 + 'BumperF/bumperFBadge_a', [E + 'BumperF/bumperFBadge_a__SLOD'], ['--lods', '0x1=0x7f'] + LABEL),
    (X2 + 'BumperF/glassBFSideMarkers_a', [E + 'BumperF/glassBumperFSideMarkers_a'], []),
    (X2 + 'BumperR/bumperR_a', [E + 'BumperR/bumperR_a', E + 'BumperR/bumperR_a__SLOD'], LABEL + REAR_INSERT),
    (X2 + 'BumperR/GlassSideMarkers_a', [E + 'BumperR/glassBumperRSideMarkers_a'], []),
    (X2 + 'BumperR/trunkBay_a', [E + 'BumperR/trunkBay_a'], []),
    (X2 + 'BumperR/trunkBay_a__SLOD', [E + 'BumperR/trunkBay_a__SLOD'], []),
    (X2 + 'Engine/engine_a', [E + 'Engine/engine_a', E + 'Engine/engine_a__SLOD'], []),
    (X2 + 'Engine/enginebay', [E + 'Engine/engineBay_a'], []),
    (X2 + 'Engine/enginebay__SLOD', [E + 'Engine/engineBay_a__SLOD'], []),
    (X2 + 'Engine/wipers_a', [E + 'Engine/wipers_a'], []),
    (X2 + 'PrimaryLights/headlightL_a', [E + 'PrimaryLights/headlightL_a'], []),
    (X2 + 'PrimaryLights/headlightR_a', [E + 'PrimaryLights/headlightR_a'], []),
    (X2 + 'PrimaryLights/glassLHL_a', [E + 'PrimaryLights/glassLHL_a'], []),
    (X2 + 'PrimaryLights/glassRHL_a', [E + 'PrimaryLights/glassRHL_a'], []),
    (X2 + 'SecondaryLights/taillightL_a', [E + 'SecondaryLights/taillightL_a'], TAIL),
    (X2 + 'SecondaryLights/taillightR_a', [E + 'SecondaryLights/taillightR_a'], TAIL),
    (X2 + 'SecondaryLights/glassLTL_a', [E + 'SecondaryLights/glassLTL_a'], []),
    (X2 + 'SecondaryLights/glassRTL_a', [E + 'SecondaryLights/glassRTL_a'], []),
    (X2 + 'SecondaryLights/taillightC_a', [E + 'SecondaryLights/taillightc_a', E + 'SecondaryLights/glassCTL_a'], []),
    (X2 + 'SecondaryLights/taillightCHMSL_a', [E + 'SecondaryLights/taillightCHMSL_a', E + 'SecondaryLights/glassCHMSL_a'], CHMSL),
    (X2 + 'Trunk/trunk_a', [E + 'Trunk/trunk_a'], []),
    (X2 + 'Trunk/trunkLiner_a', [E + 'Trunk/trunkLiner_a'], []),
    (X2 + 'Trunk/wing_a', [E + 'Trunk/wing_a'], WING),
] + [(X2 + 'Windows/' + g, [E + 'Windows/' + g], ['--material', GLASS.get(g, '@ID22_glass_window_side=base:window')] +
        (DEFROST if g == 'glassR_a' else []))
        for g in ('glassF_a', 'glassLF_a', 'glassLR_a', 'glassRF_a', 'glassRR_a', 'glassR_a')] + [
    (L2 + f'Brakes/Calipers/FOR_caliper{w}_022', [L + f'Brakes/Calipers/FOR_caliper{w}_098'],
     ['@ao-flat:FOR_caliper' + ('LF' if w[1] == 'F' else 'LR') + '_019_AO'] + (CALIPER_R if w[1] == 'R' else []) +
     [f'@place-by:{L2}Brakes/Rotors/FOR_rotor{w}_023|{L}Brakes/Rotors/FOR_rotor{w}_071'])
    for w in ('LF', 'LR', 'RF', 'RR')
] + [
    (L2 + f'Brakes/Rotors/FOR_rotor{w}_023', [L + f'Brakes/Rotors/FOR_rotor{w}_071'], ['@ao-flat:FOR_rotorLF_018_AO'] + ROTOR)
    for w in ('LF', 'LR', 'RF', 'RR')
] + [(L2 + f'Undercarriage/controlArm{w}_a', [L + f'Undercarriage/controlArm{w}_a'], []) for w in ('LF', 'LR', 'RF', 'RR')] + [
    (L2 + 'Wheels/FOR_MustangGT_15_wheelLF', [L + 'Wheels/FOR_MustangGTD_25_wheelLF'], WHEEL),
    (I2 + 'CenterConsole/centerConsoleStructure_a', [I + 'CenterConsole/centerConsoleStructure_a',
                                                     I + 'CenterConsole/centerConsoleStructure_a__SLOD'], []),
    (I2 + 'CenterStack/centerStackBezels_a', [I + 'CenterStack/centerStackBezels_a'], []),
    (I2 + 'Dash/dashPad_a', [I + 'Dash/dashPad_a'], VENTS),
    (I2 + 'Dash/dashStructure_a', [I + 'Dash/dashStructure_a', I + 'Dash/steeringWheel_a'], INTERIOR_LOD + WHEEL_LABELS + WHEEL_BADGE),
    (I2 + 'Doors/doorCardLF_a_LODS0', [I + 'Doors/doorCardLF_a'], DOOR_SPEAKERS),
    (I2 + 'Floor/floor_a', [I + 'Floor/floor_a', I + 'Floor/floor_a__SLOD', I + 'Floor/pedals_a'], []),
    (I2 + 'Floor/rollCage_a', [I + 'Floor/rollCage_race'], []),
    (I2 + 'Gauges/gaugeCluster_a', [I + 'Gauges/gaugeCluster_a'], []),
    (I2 + 'InteriorLOD/Interior_a', [I + 'InteriorLOD/interior_a'], INTERIOR_LOD),
] + [(I2 + 'InteriorWindows/' + g, [I + 'InteriorWindows/' + g], ['--material', GLASS.get(g, '@ID22_glass_window_side=base:window')] +
        (DEFROST if g == 'glassRInt_a' else []))
     for g in ('glassFInt_a', 'glassLFInt_a', 'glassLRInt_a', 'glassRFInt_a', 'glassRInt_a', 'glassRRInt_a')] + [
    (I2 + 'Pillar/overheadConsole_a', [I + 'Pillar/overheadConsole_a'], []),
    (I2 + 'Pillar/pillarTrim_a', [I + 'Pillar/pillarTrim_a'], TWEETERS),
    (I2 + 'Seats/parcelShelf_a', [I + 'Seats/parcelShelf_a', I + 'Seats/rearSeats_a', I + 'Seats/rearSeats_a__SLOD'], []),
    (I2 + 'Seats/seatL_a', [I + 'Seats/seatL_a', I + 'Seats/seatBeltL_a'], INTERIOR_LOD),
]
HIDDEN = [X2 + 'Fenders/fendersBadge_a', X2 + 'PrimaryLights/foglightL_a', X2 + 'PrimaryLights/foglightR_a',
          X2 + 'PrimaryLights/glassFoglightL_a', X2 + 'PrimaryLights/glassFoglightR_a', X2 + 'BumperR/bumperRSideMarkers_a',
          X2 + 'Trunk/trunkLiner_a__SLOD', I2 + 'Details/speakerDoorLF_a_LODS0', I2 + 'Doors/doorCardRF_a_LODS0']
# the GTD's AO map (Textures\\AO\\Swatches\\<name>_AO_AO_*), the 2015 car's it takes the place of
AO = [('hood_a', 'hood_a_AO'), ('bumperF_a', 'bumperF_a_AO'), ('bumperR_a', 'bumperR_a_AO'), ('fenders_a', 'fenders_a_AO'),
      ('doorJambs_a', 'doorJambs_a_AO'), ('skirt_a', 'skirtL_a_AO'), ('dashPad_a', 'dashPad_a_AO'),
      ('doorCardF_a', 'doorCardF_a_AO'), ('engineBay_a', 'engineBay_a_AO'), ('headlight_a', 'headlightL_a_AO'),
      ('pillarTrim_a', 'pillarTrim_a_AO'), ('rear_a', 'rear_a_AO'), ('rearSeats_a', 'rearSeats_a_AO'), ('seatF_a', 'seatF_a_AO'),
      ('taillightC_a', 'taillightC_a_AO'), ('taillight_a', 'taillightL_a_AO'), ('trunkBay_a', 'trunkBay_a_AO'),
      ('wing_a', 'wing_a_AO'), ('exhaust_a', 'exhaust_a_AO'), ('FOR_MustangGTD_25_wheelLF', 'FOR_MustangGT_15_wheelLF_AO')]
# the interior LOD's maps: the GTD's (Textures\LOD\Swatches\<car>_<name>_*), the 2015 car's they take the place of
# (<base>_<name>_<guid>); the GTD has no gloss map, so the 2015 car's (all but 3 % of it 0) is made all 0
LOD_MAPS = [('interiorLOD_DIFF', 'interior_DIFF'), ('interiorLOD_LITE', 'interior_LITE'), (None, 'interior_GLOS')]


def run(label, args):
    print('>', label, flush=True)
    return subprocess.run([sys.executable] + args).returncode == 0


def zip_path(z, name):
    """The zip's entry whose file name is `name` (any folder, any case)."""
    return next((n for n in z.namelist() if n.replace('\\', '/').split('/')[-1].lower() == name.lower()), None)


def caliper_move(fh6, mount, part, src, rotor, rotor6):
    """(A, b) that move the converted `part` (from the FH6 model `src`) so that, drawn where the base car's carbin
    draws it, it is where the FH6 car's carbin draws `src`, relative to their rotors (`rotor` the base car's part,
    `rotor6` the FH6 car's; the rotor models are the GTD's in both, drawn as their carbins say)."""
    sys.path.insert(0, TOOLS)
    import carbin
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', BASE + '.zip')) as z:
        here = carbin.model_places(z.read(zip_path(z, BASE + '.carbin')))
    found = glob.glob(os.path.join(fh6, '*.carbin'))
    if not found:
        sys.exit(f'{fh6}: no carbin')
    there = carbin.model_places(open(found[0], 'rb').read())

    def one(places, path):
        ms = places.get(path.lower().replace('\\', '/') + '.modelbin')
        if not ms or len(ms) != 1:
            sys.exit(f'{path}: {"not in the carbin" if not ms else "in the carbin more than once"}')
        return np.array(ms[0], np.float64)
    M2, M6, R2, R6 = one(here, part), one(there, src), one(here, rotor), one(there, rotor6)
    inv = np.linalg.inv(M2[:3, :3])
    return M6[:3, :3] @ inv, (M6[3, :3] - R6[3, :3] - (M2[3, :3] - R2[3, :3])) @ inv


def white_place(mount, ao_name):
    """(u, v) at the middle of the whitest even patch of one of the base car's AO maps."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', BASE + '.zip')) as z:
        a = np.asarray(swatchbin.decode_ao(z.read(zip_path(z, ao_name + '.swatchbin')))).astype(np.int64)
    h, w = a.shape
    for r in (12, 8, 5, 3, 2, 1):
        if h <= 2 * r or w <= 2 * r:
            continue
        integ = np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        y, x = np.mgrid[r:h - r, r:w - r]
        s = integ[y + r + 1, x + r + 1] - integ[y - r, x + r + 1] - integ[y + r + 1, x - r] + integ[y - r, x - r]
        k = np.unravel_index(np.argmax(s), s.shape)
        if s[k] / (2 * r + 1) ** 2 >= 230 or r == 1:
            yy, xx = k[0] + r, k[1] + r
            return round((xx + 0.5) / w, 4), round((yy + 0.5) / h, 4)


def level(z, target):
    """The GTD's AO map at `target` (in OUT) levelled to the 2015 car's: FH2's AO maps carry far more occlusion
    than FH6's (the 2015 car's front seats read 48 at the middle of theirs, the GTD's 202 of FH6's), so its values
    are moved to spread as the 2015 car's do where the same parts read them (swatchbin.level_ao)."""
    sys.path.insert(0, TOOLS)
    import carbin
    import fh6_model as fm
    import swatchbin
    entries = {n.replace('\\', '/').lower(): n for n in z.namelist()}
    reads = carbin.model_ao(z.read(zip_path(z, BASE + '.carbin')))
    name = target.replace('\\', '/').split('/')[-1].lower()
    path = os.path.join(OUT, target)
    ours_img, theirs_img = swatchbin.decode_ao(open(path, 'rb').read()), swatchbin.decode_ao(z.read(target))
    ours, theirs = [np.zeros(0)], [np.zeros(0)]
    for model, aos in reads.items():
        if name not in aos or model not in entries:
            continue
        theirs.append(swatchbin.sample(theirs_img, fm.texcoords(z.read(entries[model]), 2)))
        conv = os.path.join(OUT, entries[model])
        if os.path.isfile(conv):
            ours.append(swatchbin.sample(ours_img, fm.texcoords(open(conv, 'rb').read(), 2)))
    ours, theirs = np.concatenate(ours), np.concatenate(theirs)
    levelled = swatchbin.level_ao(ours_img, ours, theirs)
    open(path, 'wb').write(swatchbin.encode_ao(levelled, z.read(target)))
    mid = lambda v: f'{np.median(v[v >= 16]):.0f}' if (v >= 16).any() else '-'
    print(f'  levelled: the middle of its parts\' values {mid(ours)}, the 2015 car\'s {mid(theirs)}')


def lod_maps(z, fh6):
    """The interior LOD's maps (LOD_MAPS) into OUT, in the 2015 car's files' places and formats: the GTD's 256 x 256
    BC7 maps as the 2015 car's 512 x 512 ones with every mip (swatchbin.encode_bc7_map), opaque as the 2015 car's
    are (the GTD's DIFF alpha is near 0); the gloss map all 0. What failed, as a list."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    failed = []
    for src, dst in LOD_MAPS:
        prefix = f'{BASE}_{dst}_'.lower()
        target = next((n for n in z.namelist() if n.replace('\\', '/').split('/')[-1].lower().startswith(prefix)), None)
        found = glob.glob(os.path.join(fh6, 'Textures', 'LOD', 'Swatches', f'*_{src}_*.swatchbin')) if src else [None]
        if not target or not found:
            failed.append(f'LOD map {src} -> {dst} (not found)')
            continue
        print(f'> LOD map {src or "(all 0)"} as {target}', flush=True)
        path = os.path.join(OUT, target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            if src:
                image = swatchbin.decode_fh6_bc7(open(found[0], 'rb').read())
                image.putalpha(255)
                data = swatchbin.encode_bc7_map(image, z.read(target))
            else:
                data = swatchbin.flat_bc4_map(z.read(target), 0)
        except ValueError as e:
            failed.append(f'LOD map {src} -> {dst} ({e})')
            continue
        open(path, 'wb').write(data)
    return failed


def fh6_library(content, name):
    """An FH6 library texture (media\\cars\\_library\\Textures.zip, its path containing `name`) as an image."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    with zipfile.ZipFile(os.path.join(content, 'media', 'cars', '_library', 'Textures.zip')) as lib:
        entry = next((n for n in lib.namelist() if name.lower() in n.lower().replace('\\', '/')), None)
        if not entry:
            raise ValueError(f'FH6 has no {name}')
        return swatchbin.decode_fh6_texture(lib.read(entry))


def symbol_maps(z, fh6):
    """SYMBOL_MAPS into OUT, in the 2015 car's files' places (their headers and GUIDs kept). What failed, as a list."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    from PIL import Image
    failed = []
    for ours, kind, theirs in SYMBOL_MAPS:
        path = next((n for n in z.namelist() if f'{BASE}_{ours}_'.lower() in n.lower()), None)
        found = [f for f in glob.glob(os.path.join(fh6, 'Textures', 'symbols', 'Swatches', '*.swatchbin'))
                 if f'_{theirs}_'.lower() in os.path.basename(f).lower()]
        if not path or len(found) != 1:
            failed.append(f'symbols {ours} <- {theirs} (not found)')
            continue
        image = swatchbin.decode_fh6_texture(open(found[0], 'rb').read(), bc5=kind == 'bc5').convert('RGBA')
        if kind == 'bc1':  # colour over alpha (clear texels black, as the 2015 car's sheet has them)
            a = np.asarray(image).astype(np.float32)
            a[..., :3] *= a[..., 3:] / 255
            image = Image.fromarray(a.round().astype(np.uint8), 'RGBA')
        dst = os.path.join(OUT, path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(swatchbin.encode_map(image, z.read(path), kind))
        print(f'> {ours}: the GTD\'s {theirs} ({kind})')
    return failed


def wheel_backlight(z, fh6):
    """The base car's symbol material (WHEEL_BACKLIGHT) into OUT, its backlight FH6's colour. What failed, as a list."""
    sys.path.insert(0, TOOLS)
    import fh6_model
    name, model, mati, param = WHEEL_BACKLIGHT
    path = zip_path(z, name)
    blobs = fh6_model.read_bundle(open(os.path.join(fh6, model), 'rb').read())[1]
    found = next((b for b in blobs if b['tag'] == 'MatI'
                  and (fh6_model.meta(b, 'Name') or b'').decode('latin-1').strip('\0') == mati), None)
    colour = found and fh6_model._fh6_float4(found['data'], param)
    if not path or not colour:
        return [f'{name}: backlight (not found)']
    dst = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(fh6_model.mati_set(z.read(path), 'IlluminationColorColorParam', colour))
    print(f'> {path}: backlight {tuple(round(c, 3) for c in colour[:3])}, FH6\'s')
    return []


def texture_maps(z, content):
    """GRILLE_MAPS and TAIL_MAP into OUT, in the 2015 car's files' places: 512 x 512 BC7 maps with every mip, made as
    the 2015 car's interior DIFF is (swatchbin.encode_bc7_map), each keeping its file's GUID. The grilles' opacity:
    FH6's honeycomb, its mips from the fourth on more solid (x 1.35 a level), so the mesh doesn't fade to nothing
    from further off; the tail lamps' glow: FH6's gradient turned 90 degrees times its soft square. What failed, as a
    list."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    from PIL import Image, ImageChops
    if not content:
        return ['grille and tail lamp maps (no FH6 Content folder given)']
    template = z.read(zip_path(z, next(n.split('/')[-1] for n in z.namelist() if '_interior_diff_' in n.lower())))

    def target(name):
        return next((n for n in z.namelist() if name.lower() in n.lower()), None)

    def solid(level, im):
        k = 1.0 + 0.35 * max(level - 3, 0)
        return im.point(lambda a: min(255, int(a * k)))
    failed = []
    for name, src in GRILLE_MAPS:
        path = target(name)
        if not path:
            failed.append(f'{name} (not in {BASE})')
            continue
        try:
            if isinstance(src, tuple):
                im, mip = Image.new('RGBA', (512, 512), src + (255,)), None
            else:
                a = fh6_library(content, src).convert('L')
                im, mip = Image.merge('RGBA', (a, a, a, Image.new('L', a.size, 255))), \
                    lambda m, i: Image.merge('RGBA', [solid(m, i.getchannel('R'))] * 3 + [i.getchannel('A')])
            data = swatchbin.encode_bc7_map(im, template, mip, swatchbin.texture_guid(z.read(path)))
        except ValueError as e:
            failed.append(f'{name} ({e})')
            continue
        os.makedirs(os.path.dirname(os.path.join(OUT, path)), exist_ok=True)
        open(os.path.join(OUT, path), 'wb').write(data)
        print(f'> {name}: ' + (f'FH6\'s {src.split("/")[-1]}' if not isinstance(src, tuple) else f'flat {src}'))
    name, gradient, square = TAIL_MAP
    path = target(name)
    try:
        g = fh6_library(content, gradient).convert('L').resize((512, 512), Image.BICUBIC).transpose(Image.Transpose.ROTATE_90)
        s = fh6_library(content, square).convert('L').resize((512, 512), Image.BICUBIC)
        glow = ImageChops.multiply(g, s)
        data = swatchbin.encode_bc7_map(Image.merge('RGBA', (glow, glow, glow, Image.new('L', glow.size, 255))), z.read(path))
        os.makedirs(os.path.dirname(os.path.join(OUT, path)), exist_ok=True)
        open(os.path.join(OUT, path), 'wb').write(data)
        print(f'> {name}: FH6\'s gradient (turned) times its soft square')
    except (ValueError, TypeError) as e:
        failed.append(f'{name} ({e})')
    return failed


def paddle_points(fh6):
    """{PADDLES' bone: the point on its paddle (car space)} from FH6's steering wheel model: in the bone's own space,
    its meshes' box's middle across, seven eighths of the way up (its y) and its face away from the driver (z)."""
    sys.path.insert(0, TOOLS)
    import struct
    import fh6_model
    blobs = fh6_model.read_bundle(open(os.path.join(fh6, PADDLE_MODEL), 'rb').read())[1]
    bones = fh6_model.read_skel(next(b for b in blobs if b['tag'] == 'Skel')['data'])
    globals_ = fh6_model.bone_globals(bones)
    out = {}
    for bone, _ in PADDLES.values():
        i = next((k for k, b in enumerate(bones) if b[0] == bone), None)
        boxes = [np.frombuffer(fh6_model.meta(m, 'BBox'), '<f4').reshape(2, 3).astype(np.float64) for m in blobs
                 if m['tag'] == 'Mesh' and struct.unpack_from('<h', m['data'], 8)[0] == i]
        if i is None or not boxes:
            continue
        lo, hi = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
        p = np.array([(lo[0] + hi[0]) / 2, lo[1] + 0.875 * (hi[1] - lo[1]), hi[2], 1.0])
        out[bone] = (p @ globals_[i])[:3]
    return out


def locators(z, fh6):
    """Locators.xml into OUT: the base car's, with the transforms of LOCATORS the FH6 car's, and PADDLES added. What
    failed, as a list."""
    import re
    path = zip_path(z, 'Locators.xml')
    theirs = os.path.join(fh6, 'Locators.xml')
    if not path or not os.path.isfile(theirs):
        return ['Locators.xml (not found)']
    ours, theirs = z.read(path).decode('utf-8'), open(theirs, encoding='utf-8', newline='').read()

    def transform(text, name):
        m = re.search(r'<Name value="' + re.escape(name) + r'"/>\s*(<SceneTransform [^>]*/>)', text)
        return m.group(1) if m else None
    failed = []
    for name in LOCATORS:
        a, b = transform(ours, name), transform(theirs, name)
        if not a or not b:
            failed.append(f'locator {name} (not in both cars\' Locators.xml)')
            continue
        ours = ours.replace(a, b, 1)
        where = lambda t: tuple(float(x) for x in re.findall(r'value\._4[123]="([-\d.]+)"', t))
        print(f'> locator {name}: {where(a)} -> {where(b)}')
    # the paddles': stock blocks (the base car's stick shifter's, renamed), before the end
    stick = re.search(r'  <Locator Version="3">\s*<GUID [^>]*/>\s*<SrcGUID [^>]*/>\s*<Name value="stickShift"/>.*?</Locator>\r?\n',
                      ours, re.S)
    points = paddle_points(fh6)
    for name, (bone, guid) in PADDLES.items():
        if f'<Name value="{name}"/>' in ours or not stick or bone not in points:
            failed.append(f'locator {name} ({"there already" if stick and bone in points else "no stickShift or no " + bone})')
            continue
        x, y, zz = points[bone]
        cells = {f'{r}{c}': float(r == c) for r in '1234' for c in '1234'}
        cells.update({'41': x, '42': y, '43': zz})
        block = re.sub(r'<SceneTransform [^>]*/>', '<SceneTransform ' + ' '.join(f'value._{k}="{v:.6f}"' for k, v in cells.items()) + '/>',
                       stick.group())
        block = re.sub(r'(<(?:Src)?GUID value=")[^"]+', lambda m: m.group(1) + guid, block)
        ours = ours.replace('</CarLocators>', block.replace('"stickShift"', f'"{name}"') + '</CarLocators>', 1)
        print(f'> locator {name}: added, on {bone} at {(round(float(x), 4), round(float(y), 4), round(float(zz), 4))}')
    open(os.path.join(OUT, path), 'wb').write(ours.encode('utf-8'))
    return failed


def dash_page(z):
    """DASH_PAGE into OUT in the base car's page's place, and its words' texture (DASH_LABELS). What failed, as a
    list."""
    sys.path.insert(0, TOOLS)
    import swatchbin
    from PIL import Image, ImageDraw, ImageFont
    path, mfd = zip_path(z, BASE + '.xaml'), zip_path(z, BASE + '_MFD.swatchbin')
    if not path or not mfd:
        return [f'{DASH_PAGE} ({BASE} has no page or MFD texture)']
    os.makedirs(os.path.join(OUT, os.path.dirname(path)), exist_ok=True)
    shutil.copyfile(os.path.join(HERE, DASH_PAGE), os.path.join(OUT, path))
    print(f'> {DASH_PAGE} as {path}')
    x0, y0, w, h = DASH_LABEL_BOX
    k = 2  # drawn at twice the size on the page, then made the texture's size
    image = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
    for text, x, y, size, colour, bold, end in DASH_LABELS:
        font = ImageFont.truetype(os.path.join(fonts, 'arialbd.ttf' if bold else 'arial.ttf'), size * k)
        draw.text(((x - x0) * k, (y - y0) * k), text, font=font, fill=colour, anchor=end + 'a')
    dst = os.path.join(OUT, os.path.dirname(mfd), f'{BASE}_{DASH_LABEL_TEXTURE}.swatchbin')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(swatchbin.encode_ui(image, z.read(mfd)))
    print(f'> its words ({len(DASH_LABELS)}) as {os.path.relpath(dst, OUT)}')
    return []


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    fh6, mount, map_csv = sys.argv[1:4]
    content = sys.argv[4] if len(sys.argv) == 5 else None
    failed = []
    for part, srcs, opts in PARTS:
        args = list(EVERY) + ([] if part.startswith(L2) else PAINTED) + (['--interior'] + CABIN if part.startswith(I2) else [])
        for o in opts:
            if o == '@polar' or o.startswith(('@place-by:', '@density:')):
                continue
            if o.startswith('@ao-flat:'):
                u, v = white_place(mount, o[len('@ao-flat:'):])
                args += ['--ao-at', f'{u},{v}']
            else:
                args.append(o)
        convert = [os.path.join(TOOLS, 'fh6_model.py'), mount, BASE, part + '.modelbin', '-']
        if len(srcs) == 1:
            if not run(f'{srcs[0]} as {part}', convert + [os.path.join(fh6, srcs[0] + '.modelbin'),
                                                          os.path.join(OUT, part + '.modelbin'), '--map', map_csv,
                                                          '--keep-place'] + args):
                failed.append(part)
            elif '@polar' in opts and not run(f'{part}: rotor face unwrapped', [os.path.join(TOOLS, 'fh6_model.py'), 'polar',
                                                                              os.path.join(OUT, part + '.modelbin')] + [str(x) for x in POLAR]):
                failed.append(part + ' (polar)')
            for o in opts:
                if o.startswith('@density:') and part not in failed:
                    if not run(f'{part}: UV density', [os.path.join(TOOLS, 'fh6_model.py'), 'density',
                                                      os.path.join(OUT, part + '.modelbin')] + o[len('@density:'):].split('|')):
                        failed.append(part + ' (density)')
                if o.startswith('@place-by:') and part not in failed:
                    A, b = caliper_move(fh6, mount, part, srcs[0], *o[len('@place-by:'):].split('|'))
                    if not run(f'{part}: moved by {np.round(b, 4)}' + (', mirrored' if np.linalg.det(A) < 0 else ''),
                               [os.path.join(TOOLS, 'fh6_model.py'), 'place', os.path.join(OUT, part + '.modelbin')] +
                               [f'{x:.9g}' for x in list(A.ravel()) + list(b)]):
                        failed.append(part + ' (place)')
            continue
        pieces = []
        for src in srcs:
            piece = os.path.join(OUT, '.pieces', os.path.basename(src) + '.modelbin')
            if run(f'{src} (for {part})', convert + [os.path.join(fh6, src + '.modelbin'), piece, '--map', map_csv,
                                                      '--keep-place'] + args):
                pieces.append(piece)
            else:
                failed.append(f'{part} ({src})')
        if pieces and not run(f'{part}: {len(pieces)} merged', [os.path.join(TOOLS, 'fh6_model.py'), 'merge', mount, BASE,
                                                                part + '.modelbin', os.path.join(OUT, part + '.modelbin')] + pieces):
            failed.append(part + ' (merge)')
    for part in HIDDEN:
        if not run(f'{part} hidden', [os.path.join(TOOLS, 'fh6_model.py'), 'hide', mount, BASE, part + '.modelbin',
                                      os.path.join(OUT, part + '.modelbin')]):
            failed.append(part + ' (hide)')
    with zipfile.ZipFile(os.path.join(mount, 'media', 'cars', BASE + '.zip')) as z:
        for src, dst in AO:
            found = glob.glob(os.path.join(fh6, 'Textures', 'AO', 'Swatches', src + '_AO_AO_*.swatchbin'))
            target = zip_path(z, dst + '.swatchbin')
            if not found or not target:
                failed.append(f'AO {src} -> {dst} (not found)')
                continue
            if not run(f'AO {src} as {target}', [os.path.join(TOOLS, 'swatchbin.py'), 'ao', found[0], mount, BASE, target,
                                                 os.path.join(OUT, target)]):
                failed.append(f'AO {src} -> {dst}')
                continue
            level(z, target)
        failed += lod_maps(z, fh6)
        failed += locators(z, fh6)
        failed += dash_page(z)
        failed += texture_maps(z, content)
        failed += symbol_maps(z, fh6)
        failed += wheel_backlight(z, fh6)
    print(f'\n{len(failed)} failed (the 2015 car\'s stays):' if failed else '\nall made')
    for f in failed:
        print('  ' + f)


if __name__ == '__main__':
    main()
