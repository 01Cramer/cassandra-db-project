from cassandra.cluster import Cluster


class AuctionDatabase:
    def __init__(self, keyspace='auction_service'):
        self.contact_points = ['127.0.0.1']
        self.port = 9042
        self.keyspace = keyspace
        self.cluster = None
        self.session = None

        self.connect()

    def connect(self):
        try:
            self.cluster = Cluster(
                contact_points=self.contact_points,
                port=self.port,
                protocol_version=4,
                connect_timeout=15,
            )
            self.session = self.cluster.connect()
            self.session.set_keyspace(self.keyspace)
            print("Connected to DB")
        except Exception as e:
            print(f"!Connection to DB Failed! {e}")
            raise

    def close(self):
        if self.session:
            self.session.shutdown()
        if self.cluster:
            self.cluster.shutdown()
        print("Connection closed")

if __name__ == "__main__":
    db = AuctionDatabase()
    db.close()