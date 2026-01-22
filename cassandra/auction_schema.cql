CREATE KEYSPACE IF NOT EXISTS auction_service
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 3
};

USE auction_service;

-- EVENT LOG
CREATE TABLE IF NOT EXISTS auction_events (
    auction_id uuid,
    auction_name text,
    event_time timeuuid,
    event_type text,
    user_id uuid,
    amount decimal,
    PRIMARY KEY (auction_id, event_time)
) WITH CLUSTERING ORDER BY (event_time ASC);

-- SNAPSHOT (Cache)
CREATE TABLE IF NOT EXISTS auction_snapshots (
    auction_id uuid,
    auction_name text,
    owner_user_id uuid,
    state text,
    highest_bid decimal,
    winner_user_id uuid,
    buy_now_price decimal,
    PRIMARY KEY (auction_id)
);

-- LOOKUP TABLE (name -> id)
CREATE TABLE IF NOT EXISTS auction_by_name (
    auction_name text,
    auction_id uuid,
    PRIMARY KEY (auction_name)
);
