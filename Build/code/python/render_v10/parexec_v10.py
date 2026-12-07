"""parexec_v10.py - /render_v10/parexec_v10 (parameterexecuteDAT): the COMP's pulses and file par."""


def onPulse(par):
    ext = parent.RenderV10
    if par.name == 'Load':
        ext.Load()
    elif par.name == 'Bake':
        ext.Bake()
    elif par.name == 'Reset':
        ext.Reset()
    elif par.name.startswith('Touchk'):
        k = int(par.name[-1]) - 1
        ext.Press(k)
        run("parent.RenderV10.Release(%d)" % k, delayFrames=90)   # a 1.5 s test touch
    return


def onValueChange(par, prev):
    if par.name == 'Network':
        parent.RenderV10.Load()
    return
