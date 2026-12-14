"""Tiny i18n: English + Brazilian Portuguese, picked from LANG/LC_* (UPLIFT_LANG overrides)."""
from __future__ import annotations

import locale
import os

EN = {
    "app_title": "Uplift",
    "app_subtitle": "Better upscaling and frame generation for your Steam games",
    "search": "Search games",
    "no_steam": "Steam was not found.",
    "no_games": "No installed games found.",
    "detected": "Detected",
    "engine": "Engine", "api": "Graphics API", "platform": "Platform", "upscalers": "Built-in upscalers",
    "ue_plugins": "Upscaler plugins in the build",
    "anticheat": "Anti-cheat", "proton": "Compatibility tool", "none": "none", "unknown": "unknown",
    "native_linux": "Native Linux", "windows_proton": "Windows (Proton)",
    "upscaling": "Upscaling", "method": "Method", "quality": "Render resolution", "sharpness": "Sharpness",
    "monitor": "Monitor",
    "extras": "Extras", "cas": "Extra sharpening (vkBasalt CAS)", "cas_sub": "Press Home in game to toggle",
    "framegen": "Frame generation", "framegen_sub": "Interpolated frames (works in any game)",
    "fg_backend": "Frame generation backend", "fg_backend_sub": "lsfg-vk needs Lossless Scaling; MAKO FG doesn't",
    "fgb_auto": "Automatic", "fgb_lsfg": "lsfg-vk (Lossless Scaling)", "fgb_mako": "MAKO FG",
    "gamemode": "GameMode", "gamemode_sub": "CPU performance mode while playing",
    "mangohud": "MangoHud", "mangohud_sub": "FPS / frame-time overlay",
    "launch_preview": "Launch options", "apply": "Apply", "undo": "Undo", "applied_badge": "Applied",
    "recommended": "recommended",
    "m_auto": "Automatic", "m_off": "Off", "m_unreal": "Unreal Engine temporal upscaling (TAAU / TSR)",
    "m_unreal-fsr": "Unreal: turn on the game's own FSR plugin",
    "m_optiscaler": "OptiScaler → FSR 3.1", "m_gamescope-fsr": "gamescope + FSR 1",
    "m_gamescope-sgsr": "gamescope + SGSR 1", "m_mako": "MAKO Scaler (Vulkan layer)",
    "m_gamescope-nis": "gamescope + NVIDIA Image Scaling", "m_wine-fsr": "Proton-GE FSR 1",
    "q_native": "Native (100%)", "q_ultra": "Ultra quality (77%)", "q_quality": "Quality (67%)",
    "q_balanced": "Balanced (58%)", "q_performance": "Performance (50%)",
    "q_performance-plus": "Performance+ (42%)", "q_ultra-performance": "Ultra performance (33%)",
    "q_custom": "Custom…", "custom_scale": "Custom render scale (% per axis)",
    "fg_off": "Off", "fg_x2": "2× (quality)", "fg_x2-perf": "2× (performance)", "fg_x3": "3× (performance)",
    "restart_title": "Steam will restart",
    "restart_body": "Steam keeps launch options in a file it rewrites while open, so Uplift closes Steam, "
                    "saves the options and opens it again. Continue?",
    "continue": "Continue", "cancel": "Cancel", "done": "Done", "working": "Applying…",
    "undone": "Restored", "error": "Error",
    "step_unreal": "Engine.ini: {algo} at {pct}% of the resolution, reconstructed to native",
    "step_unreal_fsr": "Engine.ini: the game's {plug} plugin switched on at {ratio}× (real temporal upscaling)",
    "step_optiscaler": "OptiScaler as {dll} in the game folder (replaces {inputs} with FSR 3.1)",
    "step_gamescope": "gamescope renders {w}×{h} and upscales with {filter} to {W}×{H}",
    "step_mako": "MAKO Scaler ×{f}: pick {w}×{h} in the game's settings → scaled to {W}×{H}",
    "step_winefsr": "Proton-GE FSR 1: pick {w}×{h} (or similar) in the game's settings, fullscreen",
    "step_cas": "vkBasalt CAS sharpening ({s:.2f})",
    "step_lsfg": "lsfg-vk {mult}×: game capped at {cap} fps → {out} fps shown",
    "step_measure": "MangoHud logs the frame times of this session, so Optimize has real numbers",
    "step_mako_fg": "MAKO FG {mult}×: game capped at {cap} fps → {out} fps shown",
    "advice_native_scale": "This game has no upscaler to hook: check its own graphics menu first — an "
                           "internal resolution scale of ~{pct}% plus the game's own TAA beats any "
                           "spatial upscaler, because the engine has the motion vectors and we don't",
    "advice_unity": "Unity {rp}: its menu usually has a render-scale slider and TAA — {pct}% + TAA there "
                    "looks better than FSR 1 over the finished frame",
    "advice_ue_plugin": "This build ships AMD's {plug} plugin: the 'Unreal: turn on the game's own FSR "
                        "plugin' method enables it and gives you real temporal upscaling",
    "warn_anticheat": "Anti-cheat ({names}): Uplift won't inject DLLs into this game",
    "warn_opengl": "OpenGL game: Vulkan layers (vkBasalt, lsfg-vk) won't work",
    "warn_need_vkbasalt": "vkBasalt is not installed",
    "warn_need_lsfg": "lsfg-vk is not installed",
    "warn_need_lossless": "Lossless Scaling (Steam) is not installed — lsfg-vk needs it",
    "warn_lsfg_branch": "Lossless Scaling: switch to the 'lsfg-vk' beta branch in Steam (Properties → Betas)",
    "warn_winefsr_ge": "This only works with GE-Proton (set it in the game's Compatibility tab)",
    "warn_dlss_gtx": "DLSS-only game on a non-RTX NVIDIA card: experimental (GPU spoofing + fakenvapi)",
    "warn_gamescope_output": "More than one display: inside a desktop session gamescope can't choose "
                             "which one it opens on, so check that the game really lands on {mon} "
                             "({W}×{H}) — on another screen the image is scaled twice and you lose "
                             "the benefit",
    "warn_measure_hud": "The overlay will appear: MangoHud writes no log with it off, so measuring "
                        "means seeing it (turn off 'Measure' to play without it)",
    "warn_need_mako": "MAKO Renderer is not installed",
    "warn_fixed_ratio": "The game's FSR plugin only has fixed modes: {got}× is the nearest to the {want}× "
                        "you chose",
    "warn_mako_factor": "MAKO scales by 2× at most, so it renders at 50% instead of {pct}% "
                        "(below that, use a temporal upscaler)",
    "warn_mako_lsfg": "MAKO and lsfg-vk are both Vulkan layers of the same lineage — prefer MAKO FG here",
    "warn_opti_unreal": "Unreal game without XeSS: OptiScaler usually breaks the upscale here (the UE "
                        "plugin gives it no depth buffer) — the Unreal methods are safer",
    "warn_ue_fsr_dx12": "The FSR plugin's native backend needs DX12: add -dx12 to the game's options if it looks wrong",
    "blocked_anticheat": "Blocked: anti-cheat present",
    "blocked_unreal_run_once": "Run the game once so it creates its config, then come back",
    "blocked_no_exe": "Couldn't find the game's executable",
    "blocked_proxy_taken": "All proxy DLL names are taken (ReShade/other mods?)",
    "blocked_need_gamescope": "gamescope is not installed",
    "blocked_need_mako": "MAKO Renderer is not installed (github.com/eugeniosegala/MAKO)",
    "blocked_gamescope_filter": "This gamescope build has no such filter (SGSR needs a recent build)",
    "blocked_no_ue_plugin": "This build doesn't ship AMD's FSR plugin for Unreal",
    "fix_command_typo": "Fixed a typo in %command%",
    "fix_gamemode": "'gamemode' → 'gamemoderun'",
    "optimize": "Optimize", "measure": "Measure frame times",
    "measure_sub": "Needed by Optimize; shows the MangoHud overlay",
    "target": "Goal", "tg_quality": "Image quality", "tg_balanced": "Balanced",
    "tg_performance": "Performance / lowest latency", "tg_fps60": "60 fps at the best quality (may use FG)",
    "opt_filled": "Filled in for {target} — review and press Apply",
    "why_caps": "{gpu} · {vram} GB · class {cls} · FP16: {fp16} · packed int8 (XeSS): {dp4a}",
    "why_caps_guess": "Vulkan capabilities unavailable: VRAM came from the GPU name, so treat the "
                      "starting point as a rough guess",
    "why_no_xess": "No packed int8 acceleration: FSR 3.1 is the better swap here, not XeSS",
    "why_measured": "Measured: {avg} fps average, {low} fps 1% low → about {est} fps at '{q}'",
    "why_estimate": "No measurement yet: estimated {est} fps from a {mpix} MP budget. Play a few "
                    "minutes and press Optimize again — it then uses your own frame times",
    "why_capped": "The measured run sat at its {cap} fps cap, so it only proves the floor",
    "why_fg": "Frame generation {mult}×: about {est} fps rendered against a {want} fps goal",
    "why_fg_trade": "Frame generation 2× pays for '{q}': the GPU only has to render half of the "
                    "{want} fps, and the rest of the budget goes into resolution",
    "why_fg_anticheat": "Anti-cheat present: frame generation left off (latency matters in "
                        "competitive games, and injection is avoided here anyway)",
    "why_fg_latency": "Performance goal: frame generation off, it adds latency",
    "why_sharp": "Spatial upscaler at an aggressive ratio: sharpening raised",
    "review": "Last session", "review_btn": "Adjust",
    "rev_none": "No measured session yet — play with 'Measure' on and come back",
    "rev_headroom": "{avg} fps average with {low} fps 1% low against a {target} fps goal — there is "
                    "room: '{suggest}' should still hold it",
    "rev_short": "{avg} fps average, {low} fps 1% low against a {target} fps goal — it didn't hold: "
                 "'{suggest}' is the next step down",
    "rev_short_fg": "{avg} fps average against a {target} fps goal, already at the cheapest step — "
                    "frame generation is the lever left",
    "rev_ok": "{avg} fps average with {low} fps 1% low: on target ({target} fps), nothing to change",
    "rev_held_cap": "Held its {target} fps cap ({avg} fps average). A capped run can't show spare "
                    "headroom — to find out, try '{suggest}' and play again",
    "tools": "Tools", "missing_tools": "Optional tools missing: {names}",
    "install_hint": "Install: {cmd}",
}

PT = {
    "app_subtitle": "Upscaling e geração de quadros melhores para seus jogos da Steam",
    "search": "Buscar jogos",
    "no_steam": "A Steam não foi encontrada.",
    "no_games": "Nenhum jogo instalado encontrado.",
    "detected": "Detectado",
    "engine": "Motor", "api": "API gráfica", "platform": "Plataforma", "upscalers": "Upscalers do jogo",
    "ue_plugins": "Plugins de upscaler na build",
    "anticheat": "Anticheat", "proton": "Ferramenta de compatibilidade", "none": "nenhum",
    "unknown": "desconhecido", "native_linux": "Linux nativo", "windows_proton": "Windows (Proton)",
    "upscaling": "Upscaling", "method": "Método", "quality": "Resolução de renderização", "sharpness": "Nitidez",
    "monitor": "Monitor",
    "extras": "Extras", "cas": "Nitidez extra (vkBasalt CAS)", "cas_sub": "Home no jogo liga/desliga",
    "framegen": "Geração de quadros", "framegen_sub": "Quadros interpolados (funciona em qualquer jogo)",
    "fg_backend": "Gerador de quadros", "fg_backend_sub": "o lsfg-vk exige o Lossless Scaling; o MAKO FG não",
    "fgb_auto": "Automático", "fgb_lsfg": "lsfg-vk (Lossless Scaling)", "fgb_mako": "MAKO FG",
    "gamemode": "GameMode", "gamemode_sub": "Modo desempenho do processador durante o jogo",
    "mangohud": "MangoHud", "mangohud_sub": "FPS e tempo de quadro na tela",
    "launch_preview": "Opções de inicialização", "apply": "Aplicar", "undo": "Desfazer", "applied_badge": "Aplicado",
    "recommended": "recomendado",
    "m_auto": "Automático", "m_off": "Desligado", "m_unreal": "Upscale temporal da Unreal (TAAU / TSR)",
    "m_unreal-fsr": "Unreal: ligar o plugin FSR do próprio jogo",
    "m_optiscaler": "OptiScaler → FSR 3.1", "m_gamescope-fsr": "gamescope + FSR 1",
    "m_gamescope-sgsr": "gamescope + SGSR 1", "m_mako": "MAKO Scaler (camada Vulkan)",
    "m_gamescope-nis": "gamescope + NVIDIA Image Scaling", "m_wine-fsr": "FSR 1 do Proton-GE",
    "q_native": "Nativa (100%)", "q_ultra": "Ultra qualidade (77%)", "q_quality": "Qualidade (67%)",
    "q_balanced": "Equilibrado (58%)", "q_performance": "Desempenho (50%)",
    "q_performance-plus": "Desempenho+ (42%)", "q_ultra-performance": "Ultra desempenho (33%)",
    "q_custom": "Personalizada…", "custom_scale": "Escala personalizada (% por eixo)",
    "fg_off": "Desligada", "fg_x2": "2× (qualidade)", "fg_x2-perf": "2× (desempenho)", "fg_x3": "3× (desempenho)",
    "restart_title": "A Steam vai reiniciar",
    "restart_body": "A Steam guarda as opções de inicialização num arquivo que ela reescreve enquanto está "
                    "aberta. O Uplift fecha a Steam, grava as opções e abre de novo. Continuar?",
    "continue": "Continuar", "cancel": "Cancelar", "done": "Pronto", "working": "Aplicando…",
    "undone": "Restaurado", "error": "Erro",
    "step_unreal": "Engine.ini: {algo} em {pct}% da resolução, reconstruído para a nativa",
    "step_unreal_fsr": "Engine.ini: plugin {plug} do próprio jogo ligado em {ratio}× (upscale temporal de verdade)",
    "step_optiscaler": "OptiScaler como {dll} na pasta do jogo (troca {inputs} por FSR 3.1)",
    "step_gamescope": "gamescope renderiza {w}×{h} e aumenta com {filter} para {W}×{H}",
    "step_mako": "MAKO Scaler ×{f}: escolha {w}×{h} no jogo → ampliado para {W}×{H}",
    "step_winefsr": "FSR 1 do Proton-GE: escolha {w}×{h} (ou parecida) no jogo, em tela cheia",
    "step_cas": "Nitidez CAS do vkBasalt ({s:.2f})",
    "step_lsfg": "lsfg-vk {mult}×: jogo travado em {cap} fps → {out} fps na tela",
    "step_measure": "O MangoHud registra os tempos de quadro desta sessão, para o Otimizar ter números reais",
    "step_mako_fg": "MAKO FG {mult}×: jogo travado em {cap} fps → {out} fps na tela",
    "advice_native_scale": "Este jogo não tem upscaler para interceptar: veja primeiro o menu gráfico dele — "
                           "escala interna de ~{pct}% com o TAA do próprio jogo fica melhor que qualquer "
                           "upscaler espacial, porque o motor tem os vetores de movimento e nós não",
    "advice_unity": "Unity {rp}: o menu normalmente tem escala de renderização e TAA — {pct}% + TAA ali "
                    "fica melhor que FSR 1 aplicado no quadro já pronto",
    "advice_ue_plugin": "Esta versão embarca o plugin {plug} da AMD: o método 'Unreal: ligar o plugin FSR do "
                        "próprio jogo' habilita ele e te dá upscale temporal de verdade",
    "warn_anticheat": "Anticheat ({names}): o Uplift não injeta DLLs neste jogo",
    "warn_opengl": "Jogo OpenGL: camadas Vulkan (vkBasalt, lsfg-vk) não funcionam",
    "warn_need_vkbasalt": "O vkBasalt não está instalado",
    "warn_need_lsfg": "O lsfg-vk não está instalado",
    "warn_need_lossless": "O Lossless Scaling (Steam) não está instalado — o lsfg-vk precisa dele",
    "warn_lsfg_branch": "Lossless Scaling: mude para o beta 'lsfg-vk' na Steam (Propriedades → Betas)",
    "warn_winefsr_ge": "Só funciona com o GE-Proton (escolha na aba Compatibilidade do jogo)",
    "warn_dlss_gtx": "Jogo só com DLSS numa NVIDIA sem RTX: experimental (spoof de GPU + fakenvapi)",
    "warn_gamescope_output": "Mais de uma tela: dentro de uma sessão gráfica o gamescope não escolhe "
                             "em qual monitor abre, então confira se o jogo realmente abre no {mon} "
                             "({W}×{H}) — em outra tela a imagem é redimensionada duas vezes e o ganho "
                             "vai embora",
    "warn_measure_hud": "O overlay vai aparecer: o MangoHud não grava log com ele desligado, então "
                        "medir é vê-lo (desligue 'Medir' para jogar sem ele)",
    "warn_need_mako": "O MAKO Renderer não está instalado",
    "warn_fixed_ratio": "O plugin FSR do jogo só tem modos fixos: {got}× é o mais próximo dos {want}× "
                        "escolhidos",
    "warn_mako_factor": "O MAKO amplia no máximo 2×, então ele renderiza em 50% em vez de {pct}% "
                        "(abaixo disso, use um upscaler temporal)",
    "warn_mako_lsfg": "MAKO e lsfg-vk são camadas Vulkan da mesma linhagem — aqui prefira o MAKO FG",
    "warn_opti_unreal": "Jogo Unreal sem XeSS: o OptiScaler costuma quebrar o upscale aqui (o plugin da "
                        "UE não entrega o depth buffer) — os métodos Unreal são mais seguros",
    "warn_ue_fsr_dx12": "O backend nativo do plugin FSR precisa de DX12: adicione -dx12 nas opções se ficar estranho",
    "blocked_anticheat": "Bloqueado: o jogo tem anticheat",
    "blocked_unreal_run_once": "Abra o jogo uma vez para ele criar a configuração e volte aqui",
    "blocked_no_exe": "Não achei o executável do jogo",
    "blocked_proxy_taken": "Todos os nomes de DLL proxy estão ocupados (ReShade/outros mods?)",
    "blocked_need_gamescope": "O gamescope não está instalado",
    "blocked_need_mako": "O MAKO Renderer não está instalado (github.com/eugeniosegala/MAKO)",
    "blocked_gamescope_filter": "Esta versão do gamescope não tem esse filtro (SGSR exige build recente)",
    "blocked_no_ue_plugin": "Esta versão do jogo não embarca o plugin FSR da AMD para Unreal",
    "fix_command_typo": "Corrigido um erro de digitação no %command%",
    "fix_gamemode": "'gamemode' → 'gamemoderun'",
    "optimize": "Otimizar", "measure": "Medir tempos de quadro",
    "measure_sub": "Necessário para o Otimizar; mostra o overlay do MangoHud",
    "target": "Objetivo", "tg_quality": "Qualidade de imagem", "tg_balanced": "Equilibrado",
    "tg_performance": "Desempenho / menor latência", "tg_fps60": "60 fps na melhor qualidade (pode usar FG)",
    "opt_filled": "Preenchido para {target} — revise e clique em Aplicar",
    "why_caps": "{gpu} · {vram} GB · classe {cls} · FP16: {fp16} · int8 empacotado (XeSS): {dp4a}",
    "why_caps_guess": "Capacidades do Vulkan indisponíveis: a VRAM saiu do nome da GPU, então trate "
                      "o ponto de partida como chute grosso",
    "why_no_xess": "Sem aceleração de int8 empacotado: aqui o FSR 3.1 é a troca melhor, não o XeSS",
    "why_measured": "Medido: {avg} fps médios, {low} fps de 1% low → cerca de {est} fps em '{q}'",
    "why_estimate": "Ainda sem medição: estimei {est} fps a partir de um orçamento de {mpix} MP. Jogue "
                    "alguns minutos e clique em Otimizar de novo — aí ele usa os seus tempos de quadro",
    "why_capped": "A medição ficou colada no limite de {cap} fps, então ela só prova o piso",
    "why_fg": "Geração de quadros {mult}×: cerca de {est} fps renderizados contra um alvo de {want} fps",
    "why_fg_trade": "A geração de quadros 2× paga o '{q}': a GPU só precisa renderizar metade dos "
                    "{want} fps, e o resto do orçamento vai para resolução",
    "why_fg_anticheat": "Tem anticheat: geração de quadros desligada (latência importa em jogo "
                        "competitivo, e aqui já evitamos injeção de qualquer forma)",
    "why_fg_latency": "Objetivo desempenho: geração de quadros desligada, ela adiciona latência",
    "why_sharp": "Upscaler espacial em proporção agressiva: nitidez aumentada",
    "review": "Última sessão", "review_btn": "Ajustar",
    "rev_none": "Nenhuma sessão medida ainda — jogue com o 'Medir' ligado e volte",
    "rev_headroom": "{avg} fps médios com {low} de 1% low contra um alvo de {target} fps — sobrou "
                    "folga: o '{suggest}' deve sustentar também",
    "rev_short": "{avg} fps médios, {low} de 1% low contra um alvo de {target} fps — não sustentou: "
                 "'{suggest}' é o degrau abaixo",
    "rev_short_fg": "{avg} fps médios contra um alvo de {target} fps, e já no degrau mais barato — "
                    "a geração de quadros é a alavanca que resta",
    "rev_ok": "{avg} fps médios com {low} de 1% low: está no alvo ({target} fps), nada a mudar",
    "rev_held_cap": "Sustentou o limite de {target} fps ({avg} fps médios). Uma corrida travada no "
                    "limite não mostra folga — para descobrir, teste o '{suggest}' e jogue de novo",
    "tools": "Ferramentas", "missing_tools": "Ferramentas opcionais faltando: {names}",
    "install_hint": "Instale: {cmd}",
}


def _lang() -> str:
    v = os.environ.get("UPLIFT_LANG") or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") \
        or os.environ.get("LANG") or (locale.getlocale()[0] or "")
    return "pt" if v.lower().startswith("pt") else "en"


LANG = _lang()
_TABLE = {**EN, **PT} if LANG == "pt" else EN


def t(key: str, **args) -> str:
    s = _TABLE.get(key, EN.get(key, key))
    try:
        return s.format(**args) if args else s
    except (KeyError, ValueError, IndexError):
        return s
