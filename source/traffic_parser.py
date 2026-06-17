import json
import os
from typing import Iterator
from dataclasses import dataclass
from source.network import Node, Network

@dataclass
class Packet:
    """
    A packet in the network
    Attributes:
        id: The ID of the packet
        source: The source node of the packet
        destination: The destination node of the packet
        size: The size of the packet in bits
        ack: Whether this packet requires acknowledgment packet
    """
    id: int
    source: Node
    destination: Node
    size: int
    ack: bool = False
    retries: int = 0
    previous_node: Node = None
    __hash__ = lambda self: hash(self.id)

@dataclass
class Event:
    """
    An event in the network
    Attributes:
        time: The time of the event in seconds
        packet: The packet associated with the event
        node: The node associated with the event
    """
    time: float
    packet: Packet
    node: Node
    _current_id = 100000
    __hash__ = lambda self: hash((self.time, self.packet.id, self.node.id))
    def __lt__(self, other):
        if not isinstance(other, Event):
            return NotImplemented
        return self.time < other.time

    def shred(self, size: int) -> list[Event]:
        """
        Shred the packet into smaller packets
        Arguments:
            size: The maximum size of each fragment in bits
        Returns:
            A list of events representing the fragments of the original packet
        """
        fragments = []
        while self.packet.size > size:
            fragment_packet = Packet(
                id=self.id_generator(),
                source=self.packet.source,
                destination=self.packet.destination,
                size=size,
                ack=self.packet.ack
            )
            fragments.append(Event(time=self.time, packet=fragment_packet, node=self.node))
            self.packet.size -= size
        fragments.append(self)
        return fragments
    @classmethod
    def id_generator(cls):
        """Generate unique IDs for packets
        Returns:
            int: A unique ID for a packet
        """
        cls._current_id += 1
        return cls._current_id

class TrafficParser:
    """
    Parser for traffic files
    Attributes:
        data: The data from the traffic file
    """
    
    def __init__(self, traffic_file: str):
        if not os.path.exists(traffic_file):
            raise FileNotFoundError(f"Traffic file {traffic_file} not found")
        with open(traffic_file, "r") as f:
            self.data = json.load(f)
    
    def parse_traffic_file(self, network: Network) -> Iterator[Event]:
        """
        Parse a traffic file and return a list of packets
        Args:
            network: The network to which the packets belong
        Yields:
            Event: An event representing a packet in the network
        """
        nodes_by_id = {node.id: node for node in network.nodes}
        for packet_data in self.data:
            packet = Packet(
                id=packet_data["id"],
                source=nodes_by_id.get(packet_data["source"]),
                destination=nodes_by_id.get(packet_data["destination"]),
                size=packet_data["size"],
                ack=packet_data.get("ack", False)
            )
            yield Event(
                time=packet_data["time"],
                packet=packet,
                node=packet.source
            )