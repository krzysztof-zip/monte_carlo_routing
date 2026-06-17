import heapq
from source.network import Network
from source.traffic_parser import TrafficParser, Event, Packet
from source.logger import Logger

MAX_PACKET_SIZE = 1000
class Simulation:
    """
    Simulation of a network
    Attributes:
        network: The network to simulate
    """
    def __init__(self, network: Network):
        self.network: Network = network
        self.traffic_parser: TrafficParser = TrafficParser("traffic.json")
        self.time: float = 0.0
        self.event_queue: list[Event] = []
        self.ack_counter: int = -1
        self.next_event_time: int = None
    next_event: Event = None
    
    def run(self, new_logger : Logger, monte_carlo : bool = False):
        self.logger = new_logger
        """Run the simulation"""
        # 1. Ładujemy CAŁY ruch z pliku na start symulacji
        # parse_traffic_file to generator, więc przelatujemy po nim pętlą
        for event in self.traffic_parser.parse_traffic_file(self.network):
            for item in event.shred(MAX_PACKET_SIZE):
                heapq.heappush(self.event_queue, item)
            

        # 2. Główna pętla: jedziemy dopóki są JAKIEKOLWIEK zdarzenia w kolejce
        while self.event_queue:
            # Pobieramy zdarzenie o najniższym czasie (wygrywa chronologicznie)
            event = heapq.heappop(self.event_queue)
            
            # Zegar symulacji przeskakuje dokładnie do momentu tego zdarzenia
            self.time = event.time

            # Logika jest prosta:
            # Jeśli pakiet jest w miejscu docelowym -> obsługa dolecenie (ARRIVE)
            # Jeśli jest gdziekolwiek indziej -> pchanie dalej (SEND)
            if event.node == event.packet.destination:
                self._handle_arrive(event)
            else:
                if not monte_carlo:
                    self._handle_send(event)
                else:
                    self._handle_send_monte_carlo(event)

    def _handle_send(self, event: Event):
        """Handle a send event (routing and pushing to next node)"""
        route = self.network.get_route(event.node, event.packet.destination)
        if not route:
            self._drop_packet(event)
            return
        channel, _ = route
        if channel.free_at > self.time:
            self._drop_packet(event)
            return
        # Ustalamy kto jest następnym wierzchołkiem za tym kanałem
        # Skoro graf jest nieskierowany, sprawdzamy który koniec kabla to nie obecny węzeł
        # Zakładam, że krawędzie w Twoim Network.graph przechowują mapowanie: graph[u][v] = Channel
        # Więc musimy znaleźć węzeł 'v' dla obecnego 'u' i tego konkretnego kanału.
        next_node = next((nb for nb, ch in self.network.graph[event.node].items() if channel == ch), None)

        if not next_node:
            return
        transmission_delay = event.packet.size / channel.capacity
        propagation_delay = channel.length / 200000000.0 #light speed in fiber ≈ 200,000,000 m/s
        channel.free_at = self.time + transmission_delay
        arrive_time = self.time + transmission_delay + propagation_delay
        heapq.heappush(self.event_queue, Event(time=arrive_time, packet=event.packet, node=next_node))
        self.logger.log(event, 'S', len(self.event_queue)) # S - Sent

    def _handle_send_monte_carlo(self, event: Event):
        """Handle a send event (routing and pushing to next node)"""
        previous = getattr(event.packet, 'previous_node', None)
        
        # 1. Losujemy następny węzeł TYLKO RAZ
        next_node = self.network.choose_route(event.node, event.packet.destination, previous)
        if not next_node:
            self._drop_packet(event)
            return
            
        # 2. Wyciągamy kanał do wylosowanego sąsiada
        channel = self.network.graph[event.node][next_node]
        if channel.free_at > self.time:
            self._drop_packet(event)
            return
        
        # 3. Liczymy czasy dla TEGO KONKRETNEGO kanału
        transmission_delay = event.packet.size / channel.capacity
        propagation_delay = channel.length / 200000000.0 # prędkość światła w światłowodzie
        
        channel.free_at = self.time + transmission_delay
        arrive_time = self.time + transmission_delay + propagation_delay
        
        # 4. Pamiętamy skąd przyszliśmy i wrzucamy zdarzenie do kolejki
        event.packet.previous_node = event.node
        heapq.heappush(self.event_queue, Event(time=arrive_time, packet=event.packet, node=next_node))
        self.logger.log(event, 'S', len(self.event_queue)) # S - Sent

    def _handle_arrive(self, event: Event):
        """Handle an arrive event at destination"""
        self.logger.log(event, 'D', len(self.event_queue)) # D - Delivered
        if event.packet.ack and event.packet.id > 0:
            self.ack_counter -= 1
            self.logger.log(event, 'A', len(self.event_queue)) # A - ACK Generated
            ack_packet = Packet(
                id=self.ack_counter, 
                source=event.node, 
                destination=event.packet.source, 
                size=64 * 8,
                ack=False 
            )
            heapq.heappush(self.event_queue, Event(time=self.time, packet=ack_packet, node=event.node))

    def _drop_packet(self, event: Event):
        """Handle a dropped packet due to congestion"""
        if event.packet.retries < 5:
            event.packet.retries += 1
            backoff_time = 2 ** event.packet.retries * 0.1 # Exponential backoff
            event.packet.previous_node = None
            heapq.heappush(self.event_queue, Event(time=self.time + backoff_time, packet=event.packet, node=event.node))
            self.logger.log(event, 'R', len(self.event_queue)) # R - Retransmission
            return
        self.logger.log(event, 'F', len(self.event_queue)) # F - Failed / Dropped
        return