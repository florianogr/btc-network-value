"""Künstliche Reihen für ln MC, gemeinsame Grundlage der Kontrollrechnungen (F29, F31)."""

import numpy as np
import pandas as pd

from nvm import config, data, econometrics


def artificial_ln_mc(simulations: int) -> dict[str, np.ndarray]:
    """Künstliche ln MC je Wachstumsvariante ("constant", "slowing"), eine Reihe je Zeile.

    Die ersten `config.MOMENTUM_MONTHS` Spalten sind die echten Werte von 2011, danach folgen die
    Monate der Stichprobe. Mit festem Seed rechnen alle Skripte mit denselben Reihen.
    """
    panel = data.load_panel("monthly")
    # Das Momentum für 2012 braucht die Monatswerte von 2011, sie stehen im S2F-Panel
    lead = pd.date_range(end=panel.index[0], periods=config.MOMENTUM_MONTHS + 1, freq="ME")
    ln_mc = np.log(data.load_panel("s2f")["CapMrktCurUSD"].loc[lead[0] :])
    clock = np.log((ln_mc.index - config.GENESIS_DATE).days.to_series(index=ln_mc.index))
    # Ein Monat Vorlauf für die erste Veränderung
    growth = econometrics.growth_paths(ln_mc.loc[lead[-2] :], clock.loc[lead[-2] :])
    return {
        variant: econometrics.simulate_ln_mc(
            ln_mc, growth[variant], simulations, config.FALSE_ALARM_SEED
        )
        for variant in growth
    }
