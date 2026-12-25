import numpy as np
import plotly.graph_objects as go

from scipy.spatial.transform import Rotation


# ==========================================
# DRONE VISUALIZATION CONFIGURATION
# ==========================================

DRONE_VISUAL_SIZES = {

    "crazyflie": 0.15,

    "hummingbird": 0.25
}


# ==========================================
# GENERATE DRONE GEOMETRY
# ==========================================

def generate_drone_geometry(
    position,
    attitude,
    model_id
):

    arm_length = DRONE_VISUAL_SIZES.get(
        model_id,
        0.15
    )

    rotor_radius = arm_length * 0.35

    body_size = arm_length * 0.3

    position = np.asarray(
        position,
        dtype=float
    )

    rotation = Rotation.from_euler(
        "xyz",
        attitude,
        degrees=True
    )

    # Convert body-frame coordinates
    # into world-frame coordinates.

    def transform(points):

        points = np.asarray(
            points,
            dtype=float
        )

        return (
            rotation.apply(points)
            + position
        )

    # ======================================
    # ROTOR CENTRES
    # ======================================

    d = arm_length / np.sqrt(2)

    rotor_centres = np.array([

        [d, d, 0],

        [-d, d, 0],

        [-d, -d, 0],

        [d, -d, 0]

    ])

    # ======================================
    # DRONE ARMS
    # ======================================

    arm_points = []

    for centre in rotor_centres:

        arm_points.extend([
            [0, 0, 0],
            centre.tolist(),
            [np.nan, np.nan, np.nan]
        ])

    arms = transform(
        arm_points
    )

    # ======================================
    # CENTRAL DRONE BODY
    # ======================================

    body = transform([

        [-body_size, -body_size, 0.02],

        [body_size, -body_size, 0.02],

        [body_size, body_size, 0.02],

        [-body_size, body_size, 0.02],

        [-body_size, -body_size, 0.02]

    ])

    # ======================================
    # ROTOR CIRCLES
    # ======================================

    rotor_points = []

    angles = np.linspace(
        0,
        2 * np.pi,
        20
    )

    for centre in rotor_centres:

        for angle in angles:

            rotor_points.append([

                centre[0]
                + rotor_radius * np.cos(angle),

                centre[1]
                + rotor_radius * np.sin(angle),

                centre[2]
            ])

        rotor_points.append(
            [np.nan, np.nan, np.nan]
        )

    rotors = transform(
        rotor_points
    )

    # ======================================
    # FORWARD HEADING INDICATOR
    # ======================================

    heading = transform([

        [0, 0, 0],

        [
            arm_length * 1.4,
            0,
            0
        ]

    ])

    return {

        "arms": arms,

        "body": body,

        "rotors": rotors,

        "heading": heading
    }


# ==========================================
# GENERATE PLOTLY DRONE TRACES
# ==========================================

def create_drone_traces(geometry):

    return [

        go.Scatter3d(

            x=geometry["arms"][:, 0],

            y=geometry["arms"][:, 1],

            z=geometry["arms"][:, 2],

            mode="lines",

            name="Drone Frame",

            line=dict(
                color="#CBD5E1",
                width=8
            ),

            showlegend=False,

            hoverinfo="skip"
        ),

        go.Scatter3d(

            x=geometry["body"][:, 0],

            y=geometry["body"][:, 1],

            z=geometry["body"][:, 2],

            mode="lines",

            name="Drone Body",

            line=dict(
                color="#22C55E",
                width=12
            ),

            showlegend=False,

            hoverinfo="skip"
        ),

        go.Scatter3d(

            x=geometry["rotors"][:, 0],

            y=geometry["rotors"][:, 1],

            z=geometry["rotors"][:, 2],

            mode="lines",

            name="Drone Rotors",

            line=dict(
                color="#38BDF8",
                width=5
            ),

            showlegend=False,

            hoverinfo="skip"
        ),

        go.Scatter3d(

            x=geometry["heading"][:, 0],

            y=geometry["heading"][:, 1],

            z=geometry["heading"][:, 2],

            mode="lines",

            name="Forward Heading",

            line=dict(
                color="#EF4444",
                width=7
            ),

            showlegend=False,

            hoverinfo="skip"
        )

    ]


# ==========================================
# CREATE FLIGHT ANIMATION
# ==========================================

def add_flight_animation(
    fig,
    telemetry,
    model_id="crazyflie",
    max_frames=160
):

    required_columns = [

        "timestamp",

        "x",

        "y",

        "altitude",

        "roll",

        "pitch",

        "yaw"
    ]

    missing_columns = [

        column

        for column in required_columns

        if column not in telemetry.columns
    ]

    if missing_columns:

        raise ValueError(
            "Missing animation telemetry: "
            + ", ".join(missing_columns)
        )

    if len(telemetry) == 0:

        raise ValueError(
            "No telemetry available for animation"
        )

    if max_frames < 2:

        raise ValueError(
            "At least two animation frames required"
        )

    data = telemetry.reset_index(
        drop=True
    )

    if not np.isfinite(
        data[required_columns].to_numpy(
            dtype=float
        )
    ).all():

        raise ValueError(
            "Invalid animation telemetry"
        )

    if np.any(
        np.diff(data["timestamp"]) < 0
    ):

        raise ValueError(
            "Telemetry timestamps are not ordered"
        )

    # ======================================
    # REDUCE ANIMATION FRAME COUNT
    # ======================================

    frame_count = min(
        max_frames,
        len(data)
    )

    indices = np.unique(
        np.linspace(
            0,
            len(data) - 1,
            frame_count
        ).astype(int)
    )

    sampled = data.iloc[
        indices
    ].reset_index(drop=True)

    # ======================================
    # INITIAL DRONE POSITION
    # ======================================

    initial = sampled.iloc[0]

    geometry = generate_drone_geometry(

        position=[
            initial["x"],
            initial["y"],
            initial["altitude"]
        ],

        attitude=[
            initial["roll"],
            initial["pitch"],
            initial["yaw"]
        ],

        model_id=model_id
    )

    # Preserve existing terrain and paths.
    # Only animate the added drone traces.

    first_trace = len(fig.data)

    for trace in create_drone_traces(
        geometry
    ):

        fig.add_trace(trace)

    fig.add_trace(
        go.Scatter3d(

            x=[initial["x"]],

            y=[initial["y"]],

            z=[initial["altitude"]],

            mode="lines",

            name="Executed Flight Trail",

            line=dict(
                color="#22C55E",
                width=8
            )
        )
    )

    moving_traces = list(
        range(
            first_trace,
            first_trace + 5
        )
    )

    # ======================================
    # GENERATE ANIMATION FRAMES
    # ======================================

    frames = []

    for index, row in sampled.iterrows():

        geometry = generate_drone_geometry(

            position=[
                row["x"],
                row["y"],
                row["altitude"]
            ],

            attitude=[
                row["roll"],
                row["pitch"],
                row["yaw"]
            ],

            model_id=model_id
        )

        frame_traces = create_drone_traces(
            geometry
        )

        trail = sampled.iloc[
            :index + 1
        ]

        frame_traces.append(
            go.Scatter3d(

                x=trail["x"],

                y=trail["y"],

                z=trail["altitude"],

                mode="lines",

                name="Executed Flight Trail",

                line=dict(
                    color="#22C55E",
                    width=8
                )
            )
        )

        frames.append(
            go.Frame(

                name=str(index),

                data=frame_traces,

                traces=moving_traces
            )
        )

    fig.frames = frames

    # ======================================
    # ANIMATION TIMING
    # ======================================

    total_duration = float(

        sampled["timestamp"].iloc[-1]

        - sampled["timestamp"].iloc[0]
    )

    frame_duration = max(
        20,

        int(
            1000 * total_duration
            / max(1, len(frames) - 1)
        )
    )

    # ======================================
    # TIMELINE SLIDER
    # ======================================

    slider_steps = []

    for index, row in sampled.iterrows():

        slider_steps.append({

            "label": (
                f'{row["timestamp"]:.2f}s'
            ),

            "method": "animate",

            "args": [

                [str(index)],

                {

                    "mode": "immediate",

                    "frame": {
                        "duration": 0,
                        "redraw": True
                    },

                    "transition": {
                        "duration": 0
                    }
                }
            ]
        })

    # ======================================
    # PLAY, PAUSE AND RESTART CONTROLS
    # ======================================

    fig.update_layout(

        updatemenus=[{

            "type": "buttons",

            "direction": "left",

            "showactive": False,

            "x": 0.0,

            "y": -0.02,

            "buttons": [

                {

                    "label": "Play",

                    "method": "animate",

                    "args": [

                        None,

                        {

                            "frame": {
                                "duration": frame_duration,
                                "redraw": True
                            },

                            "transition": {
                                "duration": 0
                            },

                            "fromcurrent": True,

                            "mode": "immediate"
                        }
                    ]
                },

                {

                    "label": "Pause",

                    "method": "animate",

                    "args": [

                        [None],

                        {

                            "frame": {
                                "duration": 0,
                                "redraw": False
                            },

                            "transition": {
                                "duration": 0
                            },

                            "mode": "immediate"
                        }
                    ]
                },

                {

                    "label": "Restart",

                    "method": "animate",

                    "args": [

                        ["0"],

                        {

                            "frame": {
                                "duration": 0,
                                "redraw": True
                            },

                            "transition": {
                                "duration": 0
                            },

                            "mode": "immediate"
                        }
                    ]
                }

            ]

        }],

        sliders=[{

            "active": 0,

            "steps": slider_steps,

            "x": 0.05,

            "y": -0.08,

            "len": 0.9,

            "currentvalue": {

                "prefix": "Simulation Time: ",

                "visible": True
            }
        }],

        uirevision="aerotwin-animation",

        margin=dict(
            l=0,
            r=0,
            b=100,
            t=40
        )
    )

    return fig