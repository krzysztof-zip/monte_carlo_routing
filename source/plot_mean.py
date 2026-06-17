import os
from collections import defaultdict
import matplotlib.pyplot as plt
#100% chat
def plot_simulation_results(folder_path: str, n: int = 10):
    """
    Rysuje wykres porównawczy bezpośrednio z plików w folderze.
    """
    # Słowniki na dane: klucz = timestamp, wartość = lista rozmiarów kolejek
    normal_data = defaultdict(list)
    mc_global_data = defaultdict(list)

    # 1. Parsowanie zwykłej symulacji (id=0)
    normal_path = os.path.join(folder_path, "simulation_0.log")
    if os.path.exists(normal_path):
        with open(normal_path, "r") as f:
            next(f)  # Olewamy nagłówek
            for line in f:
                if line.strip():
                    parts = line.split(',')
                    t = round(float(parts[0].strip()), 4)
                    normal_data[t].append(int(parts[3].strip()))

    # 2. Parsowanie symulacji Monte Carlo (id=1 do n) w jednej pętli
    for i in range(1, n + 1):
        mc_path = os.path.join(folder_path, f"simulation_{i}.log")
        if os.path.exists(mc_path):
            with open(mc_path, "r") as f:
                next(f)  # Olewamy nagłówek
                for line in f:
                    if line.strip():
                        parts = line.split(',')
                        t = round(float(parts[0].strip()), 4)
                        mc_global_data[t].append(int(parts[3].strip()))

    # 3. Wyliczanie średnich i sortowanie osi czasu, żeby wykres nie dostał padaczki
    normal_times = sorted(normal_data.keys())
    normal_queues = [sum(normal_data[t]) / len(normal_data[t]) for t in normal_times]

    mc_times = sorted(mc_global_data.keys())
    mc_queues = [sum(mc_global_data[t]) / len(mc_global_data[t]) for t in mc_times]

    # 4. Generowanie wykresu w pyplot
    plt.figure(figsize=(10, 6))
    
    if normal_times:
        plt.plot(normal_times, normal_queues, label='Zwykła symulacja (id=0)', color='blue', linewidth=2)
    if mc_times:
        plt.plot(mc_times, mc_queues, label=f'Średnia z Monte Carlo (id=1..{n})', color='orange', linewidth=2)

    plt.xlabel('Czas symulacji [s]')
    plt.ylabel('Rozmiar kolejki zdarzeń')
    plt.title('Porównanie obciążenia sieci: Zwykły algorytm vs Średnie Monte Carlo')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend()
    
    # Zapis i pokazanie
    output_plot = os.path.join(folder_path, "comparison_plot.png")
    plt.savefig(output_plot, dpi=300)

def plot_packet_delay(folder_path: str, n: int = 10):
    """
    Rysuje wykres porównujący średnie opóźnienie pakietów (latency) w czasie.
    Linia 1: Zwykła symulacja (id=0)
    Linia 2: Średnia z prób Monte Carlo (id=1..n)
    """
    # Struktura: normal_delays[t] = [lista opóźnień pakietów, które dotarły w czasie ~t]
    normal_delays = defaultdict(list)
    mc_global_delays = defaultdict(list)

    # Funkcja pomocnicza do wyciągania opóźnień z jednego pliku logu
    def parse_delays_from_log(file_path: str) -> dict[float, list[float]]:
        if not os.path.exists(file_path):
            return {}
            
        # Słownik do parowania: packet_id -> timestamp wysłania (S)
        send_times = {}
        delays_by_time = defaultdict(list)
        
        with open(file_path, "r") as f:
            next(f)  # Pomijamy nagłówek
            for line in f:
                if not line.strip():
                    continue
                parts = line.split(',')
                try:
                    t = float(parts[0].strip())
                    action = parts[1].strip()
                    p_id = int(parts[2].strip())
                    
                    if action == 'S':
                        # Zapisujemy kiedy pakiet (lub jego fragment) został wysłany
                        # Jeśli pakiet jest retransmitowany, nadpisujemy najnowszym czasem wysłania
                        send_times[p_id] = t
                    elif action == 'D' and p_id in send_times:
                        # Pakiet doleciał! Liczymy czas dryfu (obecny czas - czas wysłania)
                        delay = t - send_times[p_id]
                        t_bucket = round(t, 2)  # Grupujemy w koszyki co 0.01s dla ładniejszego wykresu
                        delays_by_time[t_bucket].append(delay)
                        
                except (ValueError, IndexError):
                    continue
        return delays_by_time

    # 1. Parsujemy plik id=0
    normal_log = os.path.join(folder_path, "simulation_0.log")
    normal_raw = parse_delays_from_log(normal_log)
    normal_times = sorted(normal_raw.keys())
    normal_y = [sum(normal_raw[t]) / len(normal_raw[t]) for t in normal_times]

    # 2. Parsujemy pętlę Monte Carlo (id=1..n)
    for i in range(1, n + 1):
        mc_log = os.path.join(folder_path, f"simulation_{i}.log")
        mc_raw = parse_delays_from_log(mc_log)
        for t, delays in mc_raw.items():
            mc_global_delays[t].extend(delays)
            
    mc_times = sorted(mc_global_delays.keys())
    mc_y = [sum(mc_global_delays[t]) / len(mc_global_delays[t]) for t in mc_times]

    # 3. Wykres Matplotlib
    plt.figure(figsize=(10, 6))
    
    if normal_times:
        plt.plot(normal_times, normal_y, label='Zwykła symulacja (id=0)', color='crimson', linewidth=2)
    if mc_times:
        plt.plot(mc_times, mc_y, label=f'Średnie opóźnienie Monte Carlo (id=1..{n})', color='teal', linewidth=2)

    plt.xlabel('Czas dostarczenia pakietu [s]')
    plt.ylabel('Średnie opóźnienie pakietu (Latency) [s]')
    plt.title('Wpływ routingu na czas dryfu pakietów w sieci')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend()
    
    output_plot = os.path.join(folder_path, "packet_delay_plot.png")
    plt.savefig(output_plot, dpi=300)

def plot_dropped_packets(folder_path: str, n: int = 10):
    """
    Rysuje skumulowaną liczbę straconych pakietów (Event = 'F') w czasie.
    """
    normal_drops = defaultdict(int)
    mc_global_drops = defaultdict(list)  # Dla każdego timestampu zbieramy dropy z różnych plików

    # 1. Parsowanie id=0
    normal_log = os.path.join(folder_path, "simulation_0.log")
    if os.path.exists(normal_log):
        with open(normal_log, "r") as f:
            next(f)
            current_sum = 0
            for line in f:
                if not line.strip(): continue
                parts = line.split(',')
                if parts[4].strip() == 'F':  # Jeśli event to Failed
                    current_sum += 1
                t = round(float(parts[0].strip()), 2)
                normal_drops[t] = current_sum

    # 2. Parsowanie MC (1..n)
    # Tworzymy pełną siatkę czasu dla wszystkich plików MC
    mc_timeline = defaultdict(lambda: [0] * n)
    
    for i in range(1, n + 1):
        mc_log = os.path.join(folder_path, f"simulation_{i}.log")
        if os.path.exists(mc_log):
            with open(mc_log, "r") as f:
                next(f)
                current_sum = 0
                for line in f:
                    if not line.strip(): continue
                    parts = line.split(',')
                    if parts[4].strip() == 'F':
                        current_sum += 1
                    t = round(float(parts[0].strip()), 2)
                    mc_timeline[t][i-1] = current_sum

    # Uzupełniamy brakujące stany (żeby wykres rósł schodkowo, a nie skakał do zera)
    # Dla id=0
    normal_times = sorted(normal_drops.keys())
    normal_y = [normal_drops[t] for t in normal_times]

    # Dla MC liczymy średnią z dropów w danym momencie czasu ze wszystkich plików
    mc_times = sorted(mc_timeline.keys())
    mc_y = []
    last_known_values = [0] * n
    
    for t in mc_times:
        for run_idx in range(n):
            if mc_timeline[t][run_idx] == 0 and last_known_values[run_idx] != 0:
                mc_timeline[t][run_idx] = last_known_values[run_idx]
            else:
                last_known_values[run_idx] = mc_timeline[t][run_idx]
        
        mc_y.append(sum(mc_timeline[t]) / n)

    # 3. Wykres
    plt.figure(figsize=(10, 6))
    if normal_times:
        plt.step(normal_times, normal_y, label='Zwykła symulacja (id=0)', color='blue', where='post', linewidth=2)
    if mc_times:
        plt.step(mc_times, mc_y, label=f'Średnie dropy Monte Carlo (id=1..{n})', color='orange', where='post', linewidth=2)

    plt.xlabel('Czas symulacji [s]')
    plt.ylabel('Skumulowana liczba straconych pakietów (Failed)')
    plt.title('Porównanie strat pakietów w wyniku zatorów')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend()
    
    plt.savefig(os.path.join(folder_path, "dropped_packets_plot.png"), dpi=300)