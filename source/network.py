from dataclasses import dataclass
import heapq
from random import choices

@dataclass(frozen=True)
class Node:
    """Node in network"""
    id: int
    def __eq__(self, other):
        if not isinstance(other, Node):
            return False
        return self.id == other.id
    def __lt__(self, other):
        if not isinstance(other, Node):
            return NotImplemented
        return self.id < other.id

@dataclass
class Channel:
    """
    Channel between nodes
    Attributes:
        length: Length of channel in meters, used as bias
        capacity: Capacity of channel in bits per second
    """
    length: float
    capacity : float
    id : int
    free_at : int = 0 #half-duplex
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, Channel):
            return False
        return self.id == other.id

class Network:
    """
    Network of nodes and channels
    Attributes:
        nodes: List of nodes in the network
        channels: List of channels in the network
        graph: Graph representation of the network, where keys are nodes and values are dictionaries of neighboring nodes and their corresponding channels
        routing_table: Routing table for the network, where keys are source nodes and values are dictionaries of destination nodes and their corresponding (channel, distance) tuples
    """
    def __init__(self):
        self.nodes : list[Node] = []
        self.channels : list[Channel] = []
        self.graph : dict[Node, dict[Node, Channel]] = {}
        self.routing_table : dict[Node, dict[Node, tuple[Channel, float]]] = {}

    def add_node(self, node: Node):
        """Add a node to the network"""
        if node not in self.nodes:
            self.nodes.append(node)
            self.graph[node] = {}
        

    def add_channel(self, channel: Channel, node1: Node, node2: Node):
        """Add a channel to the network"""
        if channel not in self.channels:
            self.channels.append(channel)
            self.graph[node1][node2] = channel
            self.graph[node2][node1] = channel
    
    def get_route(self, start: Node, dest: Node) -> tuple[Channel, float] | None:
        #Written by chat!
        """
        Get the best route from start to dest using Dijkstra's algorithm in reverse (from dest to start) and caching results in routing_table
        Arguments:
            start: Starting node
            dest: Destination node
        Returns:
            A tuple of (Channel, total_length) if a route exists, or None if no route exists
        """
        # 1. Sprawdzenie cache (Hit)
        if dest in self.routing_table and start in self.routing_table[dest]:
            return self.routing_table[dest][start]

        if dest not in self.routing_table:
            self.routing_table[dest] = {}

        # Odległość do samego siebie to 0
        self.routing_table[dest][dest] = (None, 0.0)

        # Kolejka priorytetowa przechowuje tylko: (łączna_odległość, bieżący_węzeł)
        queue: list[tuple[float, Node]] = [(0.0, dest)]
        visited = set()

        while queue:
            current_dist, current_node = heapq.heappop(queue)

            if current_node in visited:
                continue
            visited.add(current_node)

            # Przeglądamy sąsiadów (w grafie nieskierowanym to nasi poprzednicy)
            for predecessor, channel in self.graph.get(current_node, {}).items():
                new_cost = current_dist + channel.length
                
                old_entry = self.routing_table[dest].get(predecessor)
                if old_entry is None or new_cost < old_entry[1]:
                    # Ponieważ idziemy ODKRYWAJĄC drogę wstecz, to żeby dojść z 'predecessor' 
                    # do 'dest' przez 'current_node', musimy NAJPIERW wejść w ten właśnie 'channel'.
                    self.routing_table[dest][predecessor] = (channel, new_cost)
                    heapq.heappush(queue, (new_cost, predecessor))

        # Zwróć wynik dla węzła startowego (lub None, jeśli nie ma połączenia)
        return self.routing_table[dest].get(start, None)
    
    def choose_route(self, start:Node, dest:Node, previous: Node) -> Node | None:
        """
        Draws next node randomingly with probabilities associated with lengths from routing table.
        Arguments:
            start: Starting node
            dest: Destination node
            previous: Previous node (to avoid going back)
        Returns:
            The next node to send the packet to, or None if no route exists
        """
        chances = {}
        for neighbor in self.graph[start]:
            if neighbor == dest:
                return neighbor
            if neighbor == previous:
                continue
            if self.get_route(neighbor, dest) is not None:
                _, length = self.get_route(neighbor, dest)
                chances[neighbor] = 1 / (length + self.graph[start][neighbor].length)
        if not chances:
            if self.get_route(previous, dest) is not None:
                return previous
            return None
        return choices(list(chances.keys()), weights=list(chances.values()))[0] if chances else None

    # def _dijkstra(self, start_node: Node):
    #     """Dijkstra's algorithm to find shortest paths from start_node"""
    #     distances = {node: float('inf') for node in self.nodes}
    #     distances[start_node] = 0
    #     priority_queue = [(0, start_node)]
    #     previous_nodes = {node: None for node in self.nodes}

    #     while priority_queue:
    #         current_distance, current_node = heapq.heappop(priority_queue)

    #         if current_distance > distances[current_node]:
    #             continue

    #         for neighbor, channel in self.graph[current_node].items():
    #             distance = current_distance + channel.length
    #             if distance < distances[neighbor]:
    #                 distances[neighbor] = distance
    #                 previous_nodes[neighbor] = current_node
    #                 heapq.heappush(priority_queue, (distance, neighbor))

    #     return distances, previous_nodes
    
    # def _route(self, start, dest):
    #     if self.routing_table[start][dest] == -1:
    #         return None
    #     if self.routing_table[start][dest] is not None:
    #         return self.routing_table[start][dest]
    #     self.routing_table[start][dest] = -1
    #     self.routing_table[start][dest] = min(self.graph[start][i] + self.route(i, dest) for i in self.graph[start] if self.route(i, dest) is not None)
    #     return self.routing_table[start][dest]