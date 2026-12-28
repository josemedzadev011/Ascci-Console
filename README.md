# ◆ BLK · Blackstone Medical Services

El workspace de Blackstone en la terminal: una intro corta y un panel con los proyectos
de la empresa, su estado en git y, cuando lo pides, el detalle de **dónde quedamos**.

```
blk            intro + panel interactivo
blk --no-anim  directo al panel (o BLK_NO_ANIM=1)
blk ls         tabla de proyectos en modo texto
blk open etl   abrir un proyecto en el editor
blk sync       clonar los proyectos con repo que falten en esta máquina
blk config     abrir la configuración
```

## Panel

| Tecla | Acción |
|---|---|
| `↑` `↓` / `1`–`9` | elegir proyecto |
| `⏎` | abrir o cerrar el detalle del proyecto seleccionado |
| `e` / `o` / `t` | abrir en el editor / abrir la carpeta / abrir una terminal ahí |
| `p` / `s` / `l` | `git pull` / `git status` / `git log` (clona el proyecto si no está en la máquina) |
| `r` | refrescar el estado de todos los proyectos |
| `q` | salir |

El detalle muestra los remotos, la rama y su estado frente a GitHub, el último commit,
los archivos tocados recientemente, los cambios sin commit y los commits recientes.

## Instalación

Requiere Python 3.11+ y git. Funciona en macOS, Omarchy/Linux y Windows Terminal.

```bash
pipx install git+https://github.com/TU_USUARIO/blackstone-cli    # los 3 sistemas
```

**macOS / Linux sin pipx:**

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
ln -sf "$PWD/.venv/bin/blk" ~/.local/bin/blk
```

**Windows (PowerShell) sin pipx:**

```powershell
py -m venv .venv; .venv\Scripts\pip install -e .
# agrega .venv\Scripts al PATH
```

En macOS y Windows funcionan `blk` y `BLK`. En Linux agrega `alias BLK=blk` a tu `~/.bashrc`.

## Configuración

`~/.config/blk/config.toml` (en Windows, `%APPDATA%\blk\config.toml`):

```toml
[base]                      # carpeta base en cada sistema
macos   = "~/Library/CloudStorage/OneDrive-…/Jose"
windows = "~/Blackstone Medical Services/…/Jose"
linux   = "~/blackstone"

[[project]]
name = "ETL"
path = "ETL"                # relativa a la base
repo = "https://github.com/…/ETL-BMS.git"
```

Con `repo` puesto, en una máquina sin OneDrive (como Omarchy) basta con `blk sync`.
