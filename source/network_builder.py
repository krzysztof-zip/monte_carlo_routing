import json
import os

from source.network import Channel, Network, Node

def build_network_from_file(file_path: str) -> Network:
    """Build a network from a JSON file"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File {file_path} not found")

    with open(file_path, "r") as f:
        data = json.load(f)

    network: Network = Network()
    for node in data["nodes"]:
        network.add_node(Node(id=int(node["id"])))

    for channel_data in data["channels"]:
        channel = Channel(id=int(channel_data["id"]), length=float(channel_data["length"]), capacity=float(channel_data["capacity"]))
        node1 = next((n for n in network.nodes if n.id == int(channel_data["source"])), None)
        node2 = next((n for n in network.nodes if n.id == int(channel_data["target"])), None)
        
        if not node1 or not node2:
            raise ValueError
        network.add_channel(channel, node1, node2)

    return network