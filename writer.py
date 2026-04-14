import os
import socket
import time
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

#comment
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger(__name__)

TABLE_NAME = os.environ.get("TABLE_NAME", "test-data")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
# POD_NAME is injected by the Kubernetes downward API (see k8s/deployment.yaml).
POD_NAME = os.environ.get("POD_NAME", socket.gethostname())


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
                KeySchema=[
                    {"AttributeName": "pod_id", "KeyType": "HASH"},
                    {"AttributeName": "timestamp", "KeyType": "RANGE"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "pod_id", "AttributeType": "S"},
                    {"AttributeName": "timestamp", "AttributeType": "S"},
                ],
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
            "pod_id": POD_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "counter": counter,
        }
        table.put_item(Item=item)
        log.info("Wrote item #%d from pod '%s'", counter, POD_NAME)
        time.sleep(60)


if __name__ == "__main__":
    main()
