from cassandra.cluster import Cluster
from cassandra.query import SimpleStatement
from schema import CQL_SCHEMA

class AuctionDatabase:
    def __init__(self, contact_points=['127.0.0.1'], port=9042, keyspace='auction_system'):
        self.contact_points = contact_points
        self.port = port
        self.keyspace = keyspace
        self.cluster = None
        self.session = None

        self.connect()
        self.initialize_database()

    def connect(self):
        try:
            self.cluster = Cluster(
                contact_points=self.contact_points,
                port=self.port,
                protocol_version=4,
                connect_timeout=30
            )
            self.session = self.cluster.connect()
            print("Connected to DB")
        except Exception as e:
            print("!Connection to DB Failed!")
            raise

    def initialize_database(self):
        create_keyspace = f"""
            CREATE KEYSPACE IF NOT EXISTS {self.keyspace}
            WITH replication = {{
                'class': 'SimpleStrategy',
                'replication_factor': 3
            }}
        """
        try:
            self.session.execute(create_keyspace)
            print(f"Keyspace {self.keyspace} created")
        except Exception as e:
            print(f"!Error creating keyspace{self.keyspace}: {e}!")

        self.session.set_keyspace(self.keyspace)
        for table_name, query in CQL_SCHEMA.items():
            try:
                self.session.execute(SimpleStatement(query))
                print(f"Query:{query} successfull!")
            except Exception as e:
                print(f"!Query:{query} failed!{e}")

    def close(self):
        if self.session:
            self.session.shutdown()
        if self.cluster:
            self.cluster.shutdown()
        print("Connection closed")

    def __enter__(self):
        return self
    
    def __exit__(self):
        self.close()

if __name__ == "__main__":
    try:
        db = AuctionDatabase()
        print("Success")
        db.close()
    except Exception as e:
        print("Fail")