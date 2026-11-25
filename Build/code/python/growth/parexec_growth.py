"""parexec_growth.py - /growth/parexec_growth (parameterexecuteDAT)

Growth page: Load / Next / Bake buttons, and a new network when Seed or Venue changes.
Clock page: Regrow, Scatter Now, Signal Now (from a random grown hub), Mode buttons.
Beats page: Beat Now (start a beat sprout).
"""

import random


def onValueChange(par, prev):
    if par.name in ('Seed', 'Venue'):
        if int(parent.Growth.par.Seed.eval()) != parent.Growth.Info.get('seed'):
            parent.Growth.Load()
    return


def onPulse(par):
    G = parent.Growth
    n = par.name
    if n == 'Load':
        G.Load()
    elif n == 'Next':
        G.Next()
    elif n == 'Bake':
        if G.BakeBank():
            G.Load()
    elif n == 'Regrow':
        G.Regrow()
    elif n == 'Scatternow':
        G.SetMode('gather' if G.Clock['mode'] == 'scatter' else 'scatter')
    elif n == 'Shrinknow':
        G.SetMode('shrink')
    elif n == 'Beatnow':
        G.FireBeat()
    elif n == 'Signalnow':
        dR = G.Arrays.get('dR')
        if dR is not None:
            born = [i for i, d in enumerate(dR) if d <= G.Clock['grow_t']] or list(range(len(dR)))
            G.Signal(random.choice(born))
    return
