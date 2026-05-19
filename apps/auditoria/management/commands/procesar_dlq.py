import json
from django.core.management.base import BaseCommand
from django.conf import settings
from kombu import Connection, Exchange, Queue
from celery import current_app

class Command(BaseCommand):
    help = 'Rescata mensajes de las colas DLQ y los reencola en Celery (Redrive)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--queue', 
            type=str, 
            default='dlq_transient', 
            help='Nombre de la cola DLQ a procesar (ej. dlq_transient o dlq_permanent)'
        )
        parser.add_argument(
            '--max-redrives', 
            type=int, 
            default=3, 
            help='Número máximo de rescates antes de enviar a cuarentena definitiva'
        )

    def handle(self, *args, **options):
        queue_name = options['queue']
        max_redrives = options['max_redrives']
        broker_url = getattr(settings, 'CELERY_BROKER_URL', 'amqp://guest:guest@localhost:5672//')
        
        source_queue = Queue(queue_name)
        permanent_exchange = Exchange('dlq_permanent_exchange', type='direct')
        
        rescate_exitoso = 0
        a_cuarentena = 0

        self.stdout.write(self.style.WARNING(f"Iniciando escaneo de la cola: {queue_name}..."))

        with Connection(broker_url) as conn:
            with conn.SimpleQueue(source_queue) as simple_queue:
                while True:
                    try:
                        message = simple_queue.get(block=False)
                    except simple_queue.Empty:
                        break 
                    
                    headers = message.headers or {}
                    redrive_count = headers.get('x-redrive-count', 0)
                    
  
                    task_name = headers.get('x-original-task')
                    original_id = headers.get('x-original-id')

   
                    payload_dict = message.payload
                    
                    if redrive_count < max_redrives:
                        headers['x-redrive-count'] = redrive_count + 1

                        current_app.send_task(
                            task_name,
                            args=[payload_dict],
                            task_id=original_id, 
                            headers=headers
                        )
                        
                        rescate_exitoso += 1
                        self.stdout.write(self.style.SUCCESS(f" -> Mensaje rescatado a 'celery' (Intento: {headers['x-redrive-count']})"))
                    
                    else:
                      
                        headers['x-error-reason'] = f"Superó el límite de {max_redrives} redrives automáticos."
                        with conn.Producer() as producer:
                            producer.publish(
                                message.body,
                                exchange=permanent_exchange,
                                routing_key='permanent_error',
                                headers=headers,
                                content_type=message.content_type,
                                content_encoding=message.content_encoding
                            )
                        a_cuarentena += 1
                        self.stdout.write(self.style.ERROR(f" -> Límite superado. Movido a 'dlq_permanent'."))
                        
                    message.ack()
                    
        self.stdout.write(self.style.SUCCESS(
            f"\n¡Proceso finalizado! \n"
            f"✅ Rescatados: {rescate_exitoso} \n"
            f"🚫 A Cuarentena: {a_cuarentena}"
        ))