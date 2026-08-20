import sys
import os
os.environ["PYTHONIOENCODING"] = "utf-8"

from simulation import Simulator
from agent import agent

print("Iniciando Campo de Pruebas de Kaggriculture...")
sim = Simulator(debug=False)

# 1. MODO VISUAL: Jugar 1 partida y ver que hace
print("\nGrabando 1 partida visual contra el bot 'starter'...")
env = sim.run(agent, "starter", render=False)
html_output = env.render(mode="html")
with open("partida_modular.html", "w", encoding="utf-8") as f:
    f.write(html_output)
print("Partida guardada en 'partida_modular.html'.")

# 2. MODO COMPETITIVO: Medir el Win Rate de tu estrategia
print("\nEvaluando tu estrategia (10 partidas simuladas)...")
estadisticas = sim.evaluate(agent, opponent="starter", episodes=10)

print("\nRESULTADOS DEL BENCHMARK:")
print(f"Victorias: {estadisticas['wins']}")
print(f"Derrotas:  {estadisticas['losses']}")
print(f"Empates:   {estadisticas['draws']}")
print(f"Win Rate:  {estadisticas['win_rate'] * 100}%")
print(f"Dinero Medio Ganado: ${estadisticas['avg_reward']:,.2f}")