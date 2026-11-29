from .models import Scene, Layer, World3D, Object3D, Camera3D


def presets() -> list[Scene]:
    return [
        Scene(id="northern-lights", name="Northern lights", description="A quiet horizon beneath a living emerald sky.", layers=[
            Layer(name="Midnight sky", type="gradient", color="#040a19", color2="#15384a"),
            Layer(name="Distant stars", type="particles", color="#b7dedf", count=160, size=1.4, speed=.12, parallax=4),
            Layer(name="Aurora ribbons", type="aurora", color="#59f5bd", color2="#6385f6", opacity=.8, speed=.45, parallax=12),
            Layer(name="Far ridge", type="landscape", color="#142b3b", color2="#091624", y=74, size=40, parallax=8),
            Layer(name="Near ridge", type="landscape", color="#07131f", color2="#030912", y=86, size=65, parallax=20),
        ]),
        Scene(id="violet-hour", name="Violet hour", description="Soft violet currents in the space between day and night.", background="#100a24", layers=[
            Layer(name="Twilight", type="gradient", color="#160b2d", color2="#452157"),
            Layer(name="Silk", type="aurora", color="#c18aff", color2="#ff8da9", speed=.3, rotation=18, scale=1.5),
            Layer(name="Drifting light", type="particles", color="#ffcbec", size=3, count=65, speed=.4),
        ]),
        Scene(id="solstice", name="Solstice", description="Warm light, slow motion, a little room to breathe.", layers=[
            Layer(name="Golden hour", type="gradient", color="#32213c", color2="#e49a70"),
            Layer(name="Sun haze", type="aurora", color="#ffc99c", color2="#c55e80", speed=.15, opacity=.4),
            Layer(name="Dunes", type="landscape", color="#81536b", color2="#34283f", y=72, size=35),
            Layer(name="Foreground", type="landscape", color="#3f314c", color2="#191a2c", y=88, size=70),
            Layer(name="Dust", type="particles", color="#ffd7a4", count=45, size=2, speed=.2),
        ]),
        Scene(id="deep-focus", name="Deep focus", description="A minimal, gently animated clock for your desktop.", layers=[
            Layer(name="Ink", type="gradient", color="#071a20", color2="#163637"),
            Layer(name="Ambient glow", type="aurora", color="#529b8d", color2="#355b81", opacity=.3, speed=.2),
            Layer(name="Time", type="clock", color="#d5ebe4", font_size=150, y=46),
            Layer(name="Caption", type="text", text="MAKE SPACE FOR GOOD THINGS", color="#88aaa3", font_size=18, y=60),
        ]),
    ]


def presets_3d() -> list[Scene]:
    return [
        Scene(id="orbital-garden-3d", name="Orbital garden", description="A luminous sculpture suspended above a quiet stone plinth. A real-time 3D scene with soft shadows and a slowly orbiting camera.", background="#081521", duration=30, world=World3D(
            camera=Camera3D(position=(7, 4.5, 10), target=(0, 1.4, 0), orbit_speed=1.5, parallax=.3),
            fog_color="#081521", fog_density=.025, bloom=.45,
            objects=[
                Object3D(id="floor", name="Infinite floor", type="plane", position=(0, -.08, 0), rotation=(-90, 0, 0), scale=(100, 100, 100), color="#142b38", roughness=.65, metalness=.15),
                Object3D(id="plinth", name="Basalt plinth", type="cylinder", position=(0, .35, 0), scale=(1.65, .35, 1.65), color="#193c46", roughness=.32, metalness=.5),
                Object3D(id="sculpture", name="Floating knot", type="knot", position=(0, 2.1, 0), color="#89edcd", metalness=.65, roughness=.2, emissive="#2eb59c", emissive_intensity=.4, spin=(0, 9, 3), float_amplitude=.18, float_period=8),
                Object3D(id="orbit", name="Halo", type="torus", position=(0, 2.1, 0), rotation=(70, 15, 0), scale=(2.3, 2.3, .18), color="#86ddff", emissive="#55bfff", emissive_intensity=3, spin=(0, 0, -5), cast_shadow=False),
                Object3D(id="satellite", name="Satellite", type="sphere", position=(2.7, 1.2, 1), scale=(.23, .23, .23), color="#ffd3a0", emissive="#ffb271", emissive_intensity=2.5, float_amplitude=.3, float_period=5),
                Object3D(id="key-light", name="Warm key light", type="directional_light", position=(4, 7, 5), rotation=(-48, 30, 0), color="#ffe3c8", intensity=4),
                Object3D(id="rim-light", name="Cyan rim light", type="point_light", position=(-3, 3, -3), color="#69d7ff", intensity=65),
            ])),
        Scene(id="violet-monoliths-3d", name="Violet monoliths", description="Animated metallic architecture and a warm emissive sun, composed in three dimensions.", background="#1c122d", duration=24, world=World3D(
            camera=Camera3D(position=(8, 5, 12), target=(0, 1.5, 0), parallax=.5),
            fog_color="#1c122d", fog_density=.022, ambient_color="#cdb4ff", ambient_intensity=1.8, bloom=.6,
            objects=[
                Object3D(id="ground", name="Obsidian ground", type="plane", rotation=(-90, 0, 0), position=(0, -.05, 0), scale=(100, 100, 100), color="#352246", roughness=.3, metalness=.65),
                *[Object3D(id=f"pillar-{i}", name=f"Monolith {i+1}", type="box", position=((i-2)*1.8, 1.4+(i%3)*.4, -.5*abs(i-2)), scale=(.4, 1.4+(i%3)*.4, .4), rotation=(0, i*15, 0), color="#987bb7", roughness=.27, metalness=.7, float_amplitude=.1, float_period=5+i) for i in range(5)],
                Object3D(id="sun", name="Amber sun", type="sphere", position=(0, 4.7, -3.5), scale=(1.15, 1.15, 1.15), color="#ffd5ad", emissive="#ff9c64", emissive_intensity=3),
                Object3D(id="light", name="Softbox", type="directional_light", position=(-3, 8, 6), rotation=(-50, -25, 0), color="#d9c7ff", intensity=4),
                Object3D(id="backlight", name="Sun bounce", type="point_light", position=(0, 4, -2), color="#ffb078", intensity=85),
            ])),
    ]
