from source.traffic_parser import Event
import time

class Logger:
    """
    Logger for the simulation
    Attributes:
        log_file: The file to which logs will be written
    """
    def __init__(self, filepath : str, id: int = 0):
        self.log_file = f"{filepath}/simulation_{id}.log"
        with open(self.log_file, "w") as f:
            f.write("timestamp, handled, dropped, queue_size, event\n")# Header for CSV format

    def log(self, event: Event, event_type: str, queue_size: int = 0):
        """
        Log an event to the log file
        Args:
            event: The event to log
            event_type: The type of the event (e.g., 'F' for failed, 'S' for sent, 'A' for ack generated, 'D' for delivered, 'Q' for queue size update, 'R' for retransmission)
            queue_size: The size of the queue at the time of the event
        """
        with open(self.log_file, "a") as f:
            match event_type:
                case 'F': # Failed / Dropped length: int
                    f.write(f"{event.time:.4f}, 0, {event.packet.size}, {queue_size}, F\n")
                case 'S': # Sent
                    f.write(f"{event.time:.4f}, 0, 0, {queue_size}, S\n")
                case 'A': # Ack generated
                    f.write(f"{event.time:.4f}, 0, 0, {queue_size}, A\n")
                case 'D': # Delivered
                    f.write(f"{event.time:.4f},{event.packet.size},0,{queue_size},D\n")
                case 'Q': # Queue size update
                    f.write(f"{event.time:.4f}, 0, 0, {queue_size}, Q\n")
                case 'R': # Retransmission
                    f.write(f"{event.time:.4f}, 0, 0, {queue_size}, R\n")
    def filename(self):
        """Return the name of the log file"""
        return self.log_file