
from pathlib import Path
import yaml


BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"

APP_NAME = "AeroTwin"
APP_VERSION = "1.0.0"

DEFAULT_DRONE = "quadcopter"
DEFAULT_ENVIRONMENT = "open_field"


def load_yaml(filename):

    filepath = CONFIG_DIR / filename

    with open(filepath, "r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def get_drone_models():

    return load_yaml("drone_models.yaml")["drone_models"]


def get_environments():

    return load_yaml("environments.yaml")["environments"]


def get_drone_model(model_id):

    return get_drone_models().get(model_id)


def get_environment(environment_id):

    return get_environments().get(environment_id)
