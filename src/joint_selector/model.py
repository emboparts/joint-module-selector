"""Data model and constants for the joint-module selector.

The seven axes, their load-sharing weights, and the build-attribute vocabulary
are shared by the Python core, the web demo and the MCP server. Keep this file
as the single source of truth for those constants.
"""
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass(frozen=True)
class Axis:
    id: str
    name: str
    type: str      # 'pitch' | 'roll'
    f: float       # torque factor for this axis


# J1..J7 upper-body arm axes. ``f`` scales the gravity/inertial demand on roll
# axes that turn about their own link (they carry less moment than a pitch axis).
DEFS = (
    Axis('J1', 'Shoulder pitch', 'pitch', 1.00),
    Axis('J2', 'Shoulder roll',  'roll',  1.00),
    Axis('J3', 'Upper-arm roll', 'roll',  0.12),
    Axis('J4', 'Elbow pitch',    'pitch', 1.00),
    Axis('J5', 'Forearm roll',   'roll',  0.12),
    Axis('J6', 'Wrist pitch',    'pitch', 1.00),
    Axis('J7', 'Tool roll',      'roll',  0.12),
)

# Reach split across the seven links; sums to 1.0.
BL = (0.08, 0.20, 0.18, 0.08, 0.05, 0.03, 0.01)


@dataclass(frozen=True)
class Module:
    """One catalogue configuration of a joint module.

    ``gear`` / ``fc`` (force control) / ``brake`` use the vocabulary below:
      gear  : 'harmonic' | 'planetary' | '?'
      fc    : 'std' built in | 'opt' published option | 'no' not offered | '?' not published
      brake : same as fc
    Unknown values are never guessed from a model name -- they stay '?' and are
    confirmed at quotation.
    """
    id: int
    brand: str
    series: str
    model: str
    label: str
    ratio: float
    rated: float       # N.m, rated / allowable-average torque tier
    peak: float        # N.m, start-stop peak tier
    weight: float      # kg
    frame: Optional[float] = None    # mm, frame diameter
    length: Optional[float] = None   # mm
    axis: str = ''
    gear: str = '?'
    fc: str = '?'
    brake: str = '?'
    href: str = ''
    source_page: str = ''

    def as_dict(self):
        return asdict(self)


# Series-level build attributes, read from the manufacturer parameter tables
# published on emboparts.com. Kept verbatim from the main generator so the
# open-source package never drifts from the website tool.
SERIES_ATTR = {
    ('Crabnova', 'RBV3 performance series'): ('harmonic', 'std', 'std'),
    ('Crabnova', 'RMV3 industrial series'): ('harmonic', '?', 'std'),
    ('Crabnova', 'RB Lite series'): ('harmonic', 'no', 'no'),
    ('Crabnova', 'RB DNN base series'): ('harmonic', 'no', 'no'),
    ('Crabnova', 'RB FBN waist series'): ('harmonic', '?', '?'),
    ('Tongchuan', 'TCHL lightweight harmonic actuators'): ('harmonic', 'opt', 'opt'),
    ('EYOU', 'PHA lightweight series'): ('harmonic', 'no', 'no'),
    ('EYOU', 'PHU enhanced series'): ('harmonic', 'opt', 'opt'),
    ('EYOU', 'RHU humanoid series'): ('harmonic', 'opt', '?'),
    ('EYOU', 'PP planetary joint modules'): ('planetary', 'no', 'no'),
    ('EYOU', 'RP humanoid planetary joints'): ('planetary', 'no', 'no'),
    ('DAMIAO', 'DM-J planetary joint motors'): ('planetary', 'no', 'no'),
    ('DAMIAO', 'DM-JH harmonic joint motors'): ('harmonic', 'no', 'no'),
    ('Motorevo', 'PA planetary integrated joints'): ('planetary', 'no', 'no'),
    ('Synertech', 'TK-P planetary joint modules (brake option)'): ('planetary', 'no', 'opt'),
    ('Ti5', 'PRO and PRO-S rotary actuators'): ('?', '?', 'no'),
}

DEFAULT_DUTY = dict(payload=3, reach=0.6, speed=0.8, accel=2.0, sf=1.5,
                    posture=90, structK=0.3, dof=7)
