"""fh6_dash.py: a pack car's dash display page: UI\\<car>.xaml and its pictures, UI\\Textures\\*.swatchbin. The game
renders the page at 1280 x 720 and the car's screen meshes (material interiorengine/digitalgauge) show it through
their first UV set, so a page goes with the screens it was laid out for (docs/fh2-cars.md 3.7).

FH6 uses the same system: 493 of its 691 cars have a page, all 1280 x 720, with FH2's bindings, fonts and
DigitalGaugeConfig. What FH2 hasn't got: FastTextBlock (490 pages; FH2's TextBlock takes the same attributes), the
BindingGroup property element and the FillProgress attribute (in no FH2 page and not in its exe). Every other element
FH6's pages use is in FH2's exe. FH6's pictures are BC7 with straight alpha; FH2's are 32-bit, premultiplied.

  port_page()    FH6's page made FH2's: (text, the pictures it names, notes, problems)
  texture()      an FH6 dash picture made FH2's
  screen_rects() where on the page a car's screen meshes look (page pixels), from its models
  plain_page()   a page of the car's own on those screens: speed, gear, an rpm bar with its red zone
"""
import re
import struct
import xml.etree.ElementTree as ET

# the font families FH2's pages name (media\\ui\\Fonts.zip has five dash fonts); FH6's others go to the nearest
FH2_FONTS = {'dg1_arial': 'DG1_Arial', 'moire': 'Moire', 'dg2_lcd': 'DG2_LCD', 'dg5_quartzms': 'DG5_QuartzMS',
             'dg4_pf_ronda_seven': 'DG4_PF_Ronda_Seven', 'dg4_pf_rhonda': 'DG4_PF_Rhonda'}

# the element types an FH2 page may have: those FH2's 204 stock pages use, and those FH6's use whose names FH2's exe
# has (ed:Arc's Arc, ArcThickness, StartAngle and EndAngle among them)
KNOWN = {
    'BeginStoryboard', 'BezierSegment', 'BooleanAnimationUsingKeyFrames', 'BooleanToVisibilityConverter', 'Canvas',
    'Canvas.Background', 'Canvas.RenderTransform', 'ColorAnimationUsingKeyFrames', 'DiscreteBooleanKeyFrame',
    'DiscreteDoubleKeyFrame', 'DiscreteObjectKeyFrame', 'DiscreteObjectKeyFrame.Value', 'DockPanel',
    'DoubleAnimationUsingKeyFrames', 'EasingColorKeyFrame', 'EasingDoubleKeyFrame',
    'EasingDoubleKeyFrame.EasingFunction', 'EasingPointKeyFrame', 'EasingSingleKeyFrame', 'EasingThicknessKeyFrame',
    'Ellipse', 'Ellipse.Fill', 'Ellipse.RenderTransform', 'EventTrigger', 'ExponentialEase', 'GradientStop', 'Grid',
    'Grid.Background', 'Grid.RenderTransform', 'Image', 'Image.Clip', 'Image.RenderTransform', 'ImageBrush',
    'ImageBrush.RelativeTransform', 'LineSegment', 'LinearGradientBrush', 'ObjectAnimationUsingKeyFrames', 'Page',
    'Page.Resources', 'Page.Triggers', 'Path', 'Path.Data', 'Path.Fill', 'Path.RenderTransform', 'Path.Stroke',
    'PathFigure', 'PathGeometry', 'PointAnimationUsingKeyFrames', 'QuadraticEase', 'QuinticEase',
    'RadialGradientBrush', 'Rectangle', 'Rectangle.Effect', 'Rectangle.Fill', 'Rectangle.OpacityMask',
    'Rectangle.RenderTransform', 'Rectangle.Stroke', 'RotateTransform', 'Run', 'ScaleTransform', 'Setter',
    'SingleAnimationUsingKeyFrames', 'SkewTransform', 'SplineDoubleKeyFrame', 'SplinePointKeyFrame', 'Storyboard',
    'Style', 'TextBlock', 'TextBlock.RenderTransform', 'ThicknessAnimationUsingKeyFrames', 'TransformGroup',
    'TranslateTransform', 'Visibility', 'VisualState', 'VisualStateGroup', 'VisualStateManager.VisualStateGroups',
    'ed:Arc', 'ed:Arc.RenderTransform', 'local:CircularProgressEffect', 'local:CircularProgressEffect.Input',
    'local:DigitalGaugeConfig', 'local:EventFire.FzTriggers', 'local:EventFireTrigger', 'local:StoryboardController',
    'local:TintEffect', 'local:TintEffect.Input'}
PREFIX = {'http://schemas.microsoft.com/winfx/2006/xaml/presentation': '', 'clr-namespace:ForzaUI': 'local:',
          'http://schemas.microsoft.com/expression/2010/drawing': 'ed:',
          'http://schemas.microsoft.com/winfx/2006/xaml': 'x:', 'clr-namespace:System;assembly=mscorlib': 'System:'}
TEXTURE_PATH = re.compile(r'(?i)game:[/\\]media[/\\]cars[/\\]([^/\\"]+)[/\\]ui[/\\]textures[/\\]([^"]+?)\.(?:png|jpg)')
# 20 of FH6's pages name some pictures from the page's folder instead (Textures/<name>.png, .PNG or .jpg)
TEXTURE_LOCAL = re.compile(r'(?i)(source=")textures[/\\]([^"]+?)\.(?:png|jpg)(")')


def short(tag):
    """An ElementTree tag as the page spells it (prefix:Name)."""
    if tag.startswith('{'):
        ns, name = tag[1:].split('}')
        return PREFIX.get(ns, ns + ':') + name
    return tag


def font(name):
    n = name.strip().lower()
    if n in FH2_FONTS:
        return FH2_FONTS[n]
    return 'Moire' if 'moire' in n else 'DG2_LCD' if 'lcd' in n else 'DG5_QuartzMS' if 'quartz' in n else \
        'DG4_PF_Ronda_Seven' if 'ronda' in n or 'rhonda' in n else 'DG1_Arial'


def check(text):
    """Problems an FH2 page has: it doesn't parse, or has element types FH2 hasn't got."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return [f'doesn\'t parse ({e})']
    unknown = sorted({short(el.tag) for el in root.iter()} - KNOWN)
    return [f'element types FH2 hasn\'t got: {", ".join(unknown)}'] if unknown else []


def port_page(text, base):
    """FH6's page (text) as FH2's for the car whose files are named as `base` (the pack renames them with the rest):
    (text, [(FH6 car folder, or '' for the page's own, picture name)] it names, notes, problems). Its pictures are
    named as the base car's (game:/media/cars/<base>/UI/Textures/<name>.png), wherever FH6 kept them."""
    notes = []
    t = text.lstrip('﻿')
    t = re.sub(r'x:Class="(\w+)\.[^"]*"', lambda m: f'x:Class="{m.group(1)}.{base}"', t, count=1)
    n = len(re.findall(r'local:FastTextBlock\b', t))
    t = re.sub(r'local:FastTextBlock\b', 'TextBlock', t)
    if n:
        notes.append(f'{n} FastTextBlocks as TextBlocks')
    gone = 0
    for pat in (r'<(?P<t>[\w:.]*BindingGroup)\b[^>]*/>', r'<(?P<t>[\w:.]*BindingGroup)\b[^>]*>.*?</(?P=t)\s*>'):
        t, k = re.subn(pat, '', t, flags=re.S)
        gone += k
    t, k = re.subn(r'\s+FillProgress="[^"]*"', '', t)
    gone += k
    if gone:
        notes.append(f'{gone} BindingGroup / FillProgress (FH2 has none) left out')

    # a rectangle clip as the path FH2's own pages clip pictures with (the Agera's: PathGeometry, a closed figure)
    def rect_path(m):
        x, y, w, h = (float(v) for v in re.split(r'[ ,]+', m.group(1).strip()))
        return (f'<PathGeometry><PathFigure IsClosed="True" StartPoint="{x:g},{y:g}"><LineSegment Point="{x + w:g},{y:g}"/>'
                f'<LineSegment Point="{x + w:g},{y + h:g}"/><LineSegment Point="{x:g},{y + h:g}"/></PathFigure>'
                '</PathGeometry>')
    t, k = re.subn(r'<RectangleGeometry\s+Rect="([^"]+)"\s*/>', rect_path, t)
    if k:
        notes.append(f'{k} rectangle clips as paths')
    t, k = re.subn(r'<TextBlock\.Clip>.*?</TextBlock\.Clip>', '', t, flags=re.S)  # no FH2 page clips a text
    if k:
        notes.append(f'{k} text clips left out')
    fonts = set()

    def put_font(m):
        new = font(m.group(2))
        if new != m.group(2):
            fonts.add(f'{m.group(2).strip() or "(none)"} as {new}')
        return m.group(1) + new + m.group(3)
    t = re.sub(r'(FontFamily=")([^"]*)(")', put_font, t)
    t = re.sub(r'(Property="FontFamily"\s+Value=")([^"]*)(")', put_font, t)
    if fonts:
        notes.append('fonts: ' + ', '.join(sorted(fonts)))
    wanted = []

    def put_path(m):
        wanted.append((m.group(1), m.group(2)))
        return f'game:/media/cars/{base}/UI/Textures/{m.group(2)}.png'
    t = TEXTURE_PATH.sub(put_path, t)

    def put_local(m):
        wanted.append(('', m.group(2)))
        return f'{m.group(1)}game:/media/cars/{base}/UI/Textures/{m.group(2)}.png{m.group(3)}'
    t = TEXTURE_LOCAL.sub(put_local, t)
    words = sorted({v for v in re.findall(r'\bText="([^"{]*)"', t) if re.search(r'[A-CE-MOQS-Za-z]', v)})
    if words:
        notes.append(f'words the dash fonts can\'t show (they have digits and P R N D): {", ".join(words[:6])}')
    problems = check(t)
    if re.search(r'(?i)source="(?!game:)[^"{]', t):
        problems.append('pictures named otherwise than by a game: path')
    return t, sorted(set(wanted)), notes, problems


def texture(fh6_bytes):
    """An FH6 dash picture (BC7, straight alpha) as FH2's (32-bit, premultiplied), at its size."""
    import swatchbin as sb
    return sb.new_ui(sb.decode_fh6_image(fh6_bytes).convert('RGBA'))


def screen_rects(models, page=(1280, 720)):
    """Where the screens of these models (FH2 .modelbin bytes) look on the page: [(x0, y0, x1, y1)] in page pixels,
    one per group of overlapping digitalgauge meshes (LOD0), largest first."""
    import numpy as np
    import fh6_model as fm
    boxes = []
    for data in models:
        blobs = fm.read_bundle(data)[1]
        screens = {fm.blob_id(x) for x in blobs if x['tag'] == 'MatI' and 'digitalgauge' in (fm.material_path(x) or '')}
        if not screens:
            continue
        verbs = {fm.blob_id(x): x['data'] for x in blobs if x['tag'] == 'VerB'}
        layouts = {fm.blob_id(x): fm.read_vlay(x['data']) for x in blobs if x['tag'] == 'VLay'}
        ind = next(x for x in blobs if x['tag'] == 'IndB')['data']
        n, _, stride = struct.unpack_from('<IIH', ind, 0)
        idx = np.frombuffer(ind, '<u2' if stride == 2 else '<u4', count=n, offset=16).astype(np.int64)
        for m in (x for x in blobs if x['tag'] == 'Mesh'):
            d = m['data']
            if struct.unpack_from('<h', d, 0)[0] not in screens or not struct.unpack_from('<H', d, 4)[0] & 2:
                continue
            v = layouts.get(struct.unpack_from('<I', d, 49)[0])
            k = next((k for k, e in enumerate(v['elems']) if v['names'][e[0]] == 'TEXCOORD' and e[1] == 0), None) \
                if v else None
            if k is None:
                continue
            e = v['elems'][k]
            off = e[4] if e[4] >= 0 else sum(fm.FORMAT_SIZE.get(f[3], 4) for f in v['elems'][:k] if f[2] == e[2])
            ref = next((r for r in fm.mesh_refs(d) if r[1] == e[2]), None)
            if ref is None:
                continue
            start, base, count = struct.unpack_from('<iii', d, 25)
            verts = np.unique(idx[start:start + count]) + base + ref[3] // ref[2]
            raw = np.frombuffer(verbs[ref[0]], np.uint8, offset=16).reshape(-1, ref[2])
            uv = raw[verts, off:off + 4].copy().view('<u2').reshape(-1, 2) / 65535.0
            ou, su, ov, sv = struct.unpack_from('<4f', d, fm.uv_transforms_at(d))
            u, w = ou + uv[:, 0] * su, ov + uv[:, 1] * sv
            boxes.append([float(u.min()) * page[0], float(w.min()) * page[1], float(u.max()) * page[0],
                          float(w.max()) * page[1]])
    merged = []
    for b in sorted(boxes, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):
        for m in merged:
            if b[0] < m[2] and m[0] < b[2] and b[1] < m[3] and m[1] < b[3]:
                m[:] = [min(m[0], b[0]), min(m[1], b[1]), max(m[2], b[2]), max(m[3], b[3])]
                break
        else:
            merged.append(list(b))
    out = []
    for x0, y0, x1, y1 in merged:
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, page[0]), min(y1, page[1])
        if x1 - x0 >= 8 and y1 - y0 >= 8:
            out.append((round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))
    return sorted(out, key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))


def plain_page(base, rects, max_rpm, redline, mph=True, max_gear=8, min_gear=-1):
    """A page of the car's own for its screens (rects, page pixels, largest first): on the largest, an rpm bar to
    max_rpm (red from `redline`) above the speed and the gear; the rest of the page black. Digits and gear letters
    only, which is all the dash fonts have."""
    x0, y0, x1, y1 = rects[0] if rects else (240, 20, 1040, 400)
    w, h = x1 - x0, y1 - y0
    pad = round(min(w, h) * 0.06, 1)
    bx, by, bw, bh = x0 + pad, y0 + pad, w - 2 * pad, round(h * 0.16, 1)
    red = min(max(redline / max_rpm, 0.5), 1.0)
    rx, rw = round(bx + bw * red, 1), round(bw * (1 - red), 1)
    big = round(min(h * 0.5, w * 0.22), 1)
    ty = round(by + bh + (h - bh - pad - big * 1.2) / 2 + pad, 1)
    return f'''<Page
	xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
	xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
	xmlns:d="http://schemas.microsoft.com/expression/blend/2008"
    xmlns:System="clr-namespace:System;assembly=mscorlib"
    xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
    xmlns:local="clr-namespace:ForzaUI"
    mc:Ignorable="d"
	x:Class="ForzaUI.{base}">
	<!-- A plain page (fh6_dash.plain_page): an rpm bar to {max_rpm} (red from {redline}), the speed and the gear, on
	     the screen at page pixels {x0:g}-{x1:g} x {y0:g}-{y1:g}. -->
    <Page.Resources>
        <Style x:Key="TextBlockStyle" TargetType="{{x:Type TextBlock}}">
            <Setter Property="FontFamily" Value="DG1_Arial"/>
            <Setter Property="Foreground" Value="White"/>
            <Setter Property="TextWrapping" Value="NoWrap"/>
            <Setter Property="TextAlignment" Value="Right"/>
        </Style>
		<local:DigitalGaugeConfig x:Key="Config" HasClock="False" HasExternalTemp="False" UseDegreesF="False" UseMPH="{mph}" UsePsi="False" MaxBoost="20" MinBoost="1" MaxSpeed="200" HasAbsLight="False" HasStmLight="False" HasTcsLight="False" HasGAccelX="False" HasGAccelY="False" HasShiftLights="False" HasTextTach="False" HasLapPlaceInfo="False" HasTextBoost="False" HasTextGAccel="False" HasTextOdometer="False" HasTextFuel="False" MaxFuel="20" MinGear="{min_gear}" MaxGear="{max_gear}" MaxRpm="{max_rpm}"></local:DigitalGaugeConfig>
		<Storyboard x:Key="Tach">
			<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[0].(ScaleTransform.ScaleX)" Storyboard.TargetName="Tach_Bar">
				<EasingDoubleKeyFrame KeyTime="0" Value="0"/>
				<EasingDoubleKeyFrame KeyTime="0:0:1" Value="1"/>
			</DoubleAnimationUsingKeyFrames>
		</Storyboard>
    </Page.Resources>

	<Canvas x:Name="LayoutRoot" Background="Transparent" Width="1280" Height="720">
		<VisualStateManager.VisualStateGroups>
			<VisualStateGroup x:Name="NightDaySplit">
				<VisualState x:Name="Day"/>
				<VisualState x:Name="Night"/>
			</VisualStateGroup>
		</VisualStateManager.VisualStateGroups>
        <Rectangle x:Name="Background" Fill="Black" Height="720" Width="1280" Canvas.Left="0" Canvas.Top="0"/>
		<Rectangle x:Name="Tach_Track" Fill="#FF161B22" Height="{bh:g}" Width="{bw:g}" Canvas.Left="{bx:g}" Canvas.Top="{by:g}"/>
		<Rectangle x:Name="Tach_Track_Red" Fill="#FF4A0D0D" Height="{bh:g}" Width="{rw:g}" Canvas.Left="{rx:g}" Canvas.Top="{by:g}"/>
		<Rectangle x:Name="Tach_Bar" Fill="#FFF2F2F2" Height="{bh:g}" Width="{bw:g}" Canvas.Left="{bx:g}" Canvas.Top="{by:g}" RenderTransformOrigin="0,0.5" Opacity="0.85">
			<Rectangle.RenderTransform>
				<TransformGroup>
					<ScaleTransform ScaleX="0"/>
					<SkewTransform/>
					<RotateTransform/>
					<TranslateTransform/>
				</TransformGroup>
			</Rectangle.RenderTransform>
		</Rectangle>
		<TextBlock x:Name="Text_Speed" Canvas.Left="{bx:g}" Canvas.Top="{ty:g}" Width="{round(bw * 0.55, 1):g}" Text="{{Binding Speed}}" FontSize="{big:g}" TextAlignment="Right" Style="{{StaticResource TextBlockStyle}}"/>
		<TextBlock x:Name="Text_Gear" Canvas.Left="{round(bx + bw * 0.65, 1):g}" Canvas.Top="{ty:g}" Width="{round(bw * 0.35, 1):g}" Text="{{Binding Gear}}" FontSize="{big:g}" TextAlignment="Center" Style="{{StaticResource TextBlockStyle}}" Foreground="#FFF26B1D"/>
		<local:StoryboardController SeekPct="{{Binding Tach}}" Target="{{StaticResource Tach}}"/>
	</Canvas>
</Page>
'''
