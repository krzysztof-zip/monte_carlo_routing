from source.network_builder import build_network_from_file
from source.simulation import Simulation
from source.plot_mean import plot_simulation_results, plot_packet_delay, plot_dropped_packets
from source.logger import Logger
import os
import time
N = 1000
if __name__ == "__main__":
    n = N
    network = build_network_from_file("network.json")
    folder_path = f"{time.strftime('%Y-%m-%d_%H-%M-%S')}"
    os.makedirs(folder_path, exist_ok=True)
    simulation = Simulation(network)
    simulation.run(new_logger=Logger(filepath=folder_path, id=0))
    for i in range(1,n+1):
        simulation = Simulation(network)
        simulation.run(new_logger=Logger(filepath=folder_path, id=i), monte_carlo=True)

    plot_simulation_results(folder_path, n=n)
    plot_packet_delay(folder_path, n=n)
    plot_dropped_packets(folder_path, n=n)