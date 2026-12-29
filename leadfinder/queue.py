"""Optional SQS producer/worker queue helpers."""

from __future__ import annotations

import json

import boto3

from leadfinder.config import (
    AWS_REGION,
    QUEUE_ENABLED,
    SQS_MAX_MESSAGES,
    SQS_MESSAGE_GROUP_ID,
    SQS_QUEUE_URL,
    SQS_VISIBILITY_TIMEOUT,
    SQS_WAIT_SECONDS,
)
from leadfinder.utils import sha_id


def queue_enabled() -> bool:
    return QUEUE_ENABLED and bool(SQS_QUEUE_URL)


class SqsQueue:
    def __init__(self, queue_url: str):
        self.queue_url = queue_url
        self.client = boto3.client("sqs", region_name=AWS_REGION)
        self.is_fifo = queue_url.endswith(".fifo")

    def send(self, url: str, seed_url: str):
        body = json.dumps({"url": url, "seed_url": seed_url})
        params = {"QueueUrl": self.queue_url, "MessageBody": body}
        if self.is_fifo:
            params["MessageGroupId"] = SQS_MESSAGE_GROUP_ID or "leadbot"
            params["MessageDeduplicationId"] = sha_id(body)
        self.client.send_message(**params)

    def receive(self) -> list[dict]:
        resp = self.client.receive_message(
            QueueUrl=self.queue_url,
            MaxNumberOfMessages=SQS_MAX_MESSAGES,
            WaitTimeSeconds=SQS_WAIT_SECONDS,
            VisibilityTimeout=SQS_VISIBILITY_TIMEOUT,
        )
        return resp.get("Messages", [])

    def delete(self, receipt_handle: str):
        self.client.delete_message(
            QueueUrl=self.queue_url,
            ReceiptHandle=receipt_handle,
        )
