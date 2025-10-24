from flask_mail import Message
from twilio.rest import Client
import os

def send_email(mail, to_email, subject, body):
    msg = Message(subject=subject,
                  recipients=[to_email])
    msg.body = body
    mail.send(msg)

def send_sms(to_number, body):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    twilio_number = os.getenv("TWILIO_NUMBER")
    client = Client(account_sid, auth_token)
    client.messages.create(
        body=body,
        from_=twilio_number,
        to=to_number
    )
