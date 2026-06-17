import csv
import matplotlib.pyplot as plt
import time
#this part is 100% chat
def plot_simulation_results(log_filename: str):
    timestamps = []
    handled_bytes = []
    dropped_bytes = []
    queue_sizes = []
    events = []

    # 1. Odczyt danych z pliku logu (CSV)
    with open(log_filename, mode='r') as f:
        reader = csv.reader(f)
        next(reader)  # Pomijamy nagłówek (timestamp, handled...)
        
        for row in reader:
            if not row:
                continue
            timestamps.append(float(row[0]))
            handled_bytes.append(int(row[1]))
            dropped_bytes.append(int(row[2]))
            queue_sizes.append(int(row[3]))
            events.append(row[4].strip())

    # 2. Tworzymy okno z dwoma wykresami (jeden pod drugim)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

    # --- WYKRES 1: Rozmiar kolejki w czasie ---
    # Pokazuje jak bardzo sieć się korkowała i czy pakiety czekały na retry
    ax1.plot(timestamps, queue_sizes, color='orange', label='Queue Size (DES Event Count)', linewidth=1.5)
    ax1.set_ylabel('Events in Queue')
    ax1.set_title('Network Congestion Over Time')
    ax1.grid(True, linestyle='--', alpha=0.6)
    ax1.legend()

    # --- WYKRES 2: Skumulowane dostarczone dane (Throughput) ---
    # Liczymy sumę bieżącą (cumsum), żeby zobaczyć stabilny wzrost odebranych danych
    cumulative_handled = []
    current_sum = 0
    for b in handled_bytes:
        current_sum += b
        cumulative_handled.append(current_sum / (1024 * 8)) # Zamiana bitów na Kilobajty (KB)

    ax2.plot(timestamps, cumulative_handled, color='green', label='Total Data Delivered', linewidth=2)
    ax2.set_xlabel('Simulation Time (s)')
    ax2.set_ylabel('Delivered Data (KB)')
    ax2.set_title('Throughput Performance')
    ax2.grid(True, linestyle='--', alpha=0.6)
    ax2.legend()

    # Dopasowanie układu i wyświetlenie okna
    plt.tight_layout()
    plt.savefig(f"plot_{time.strftime('%Y-%m-%d_%H-%M-%S')}.png", dpi=300)