import os
import time
import uuid
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logging.basicConfig(level=logging.INFO, format="%(asctime)s [writer] %(message)s")
log = logging.getLogger(__name__)

TABLE_NAME = os.environ.get("TABLE_NAME", "test-data")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")


def get_table():
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    table = dynamodb.Table(TABLE_NAME)
    try:
        table.load()
        log.info("Table '%s' already exists.", TABLE_NAME)
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            log.info("Creating table '%s'...", TABLE_NAME)
            table = dynamodb.create_table(
                TableName=TABLE_NAME,
                KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
            table.wait_until_exists()
            log.info("Table '%s' created.", TABLE_NAME)
        else:
            raise
    return table


def main():
    table = get_table()
    counter = 0
    while True:
        counter += 1
        item = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "counter": counter,
        }
        table.put_item(Item=item)
        log.info("Wrote item #%d: %s", counter, item["id"])
        time.sleep(60)


if __name__ == "__main__":
    main()
