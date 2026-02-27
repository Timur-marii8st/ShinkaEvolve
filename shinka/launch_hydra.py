#!/usr/bin/env python3
from pathlib import Path
from dotenv import load_dotenv
import hydra
from omegaconf import DictConfig, OmegaConf
from shinka.core import EvolutionRunner

SENSITIVE_FIELD_MARKERS = (
    "api_key",
    "key",
    "token",
    "secret",
    "password",
    "passwd",
    "authorization",
)


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in SENSITIVE_FIELD_MARKERS)


def _redact_sensitive_values(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if _is_sensitive_key(str(k)):
                out[k] = "***REDACTED***"
            else:
                out[k] = _redact_sensitive_values(v)
        return out
    if isinstance(obj, list):
        return [_redact_sensitive_values(v) for v in obj]
    return obj


@hydra.main(config_path="../configs", config_name="config", version_base=None)
def main(cfg: DictConfig):
    env_path = Path.cwd() / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)

    resolved_cfg = OmegaConf.to_container(cfg, resolve=True)
    redacted_cfg = _redact_sensitive_values(resolved_cfg)
    print("Experiment configurations:")
    print(OmegaConf.to_yaml(OmegaConf.create(redacted_cfg), resolve=True))

    job_cfg = hydra.utils.instantiate(cfg.job_config)
    db_cfg = hydra.utils.instantiate(cfg.db_config)
    evo_cfg = hydra.utils.instantiate(cfg.evo_config)

    evo_runner = EvolutionRunner(
        evo_config=evo_cfg,
        job_config=job_cfg,
        db_config=db_cfg,
        verbose=cfg.verbose,
    )
    evo_runner.run()


if __name__ == "__main__":
    main()
