from copy import deepcopy

from rotorpy.vehicles.crazyflie_params import (
    quad_params as crazyflie_params
)

from rotorpy.vehicles.hummingbird_params import (
    quad_params as hummingbird_params
)


DRONE_MODELS = {

    "crazyflie": {
        "name": "Crazyflie Quadrotor",
        "parameters": crazyflie_params
    },

    "hummingbird": {
        "name": "AscTec Hummingbird",
        "parameters": hummingbird_params
    }
}


def get_physics_model(model_id):

    if model_id not in DRONE_MODELS:

        raise ValueError(
            f"Unsupported drone model: {model_id}"
        )

    return deepcopy(
        DRONE_MODELS[model_id]
    )