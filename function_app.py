import azure.functions as func
import logging
import os
import json
from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.storage.blob import BlobServiceClient

app = func.FunctionApp()

@app.blob_trigger(arg_name="myblob", path="useruploads/{name}", connection="STORAGE_CONNECTION_STRING")
def document_processing_trigger(myblob: func.InputStream):
    logging.info(f"Processing File: {myblob.name}")

    try:
        # Initialize Document Intelligence
        endpoint = os.environ["DOC_INTEL_ENDPOINT"]
        key = os.environ["DOC_INTEL_KEY"]
        document_analysis_client = DocumentAnalysisClient(
            endpoint=endpoint, credential=AzureKeyCredential(key)
        )

        # Extract Text
        file_bytes = myblob.read()
        poller = document_analysis_client.begin_analyze_document(
            "prebuilt-read", document=file_bytes
        )
        result = poller.result()

        extracted_text = ""
        for page in result.pages:
            for line in page.lines:
                extracted_text += line.content + "\n"

        # Construct JSON Data Structure
        original_filename = myblob.name.split('/')[-1]
        json_filename = f"{original_filename}.json"
        
        output_data = {
            "original_file": original_filename,
            "transcription": extracted_text
        }
        json_bytes = json.dumps(output_data, indent=4).encode('utf-8')

        # Push JSON to processedresults container
        connection_string = os.environ["STORAGE_CONNECTION_STRING"]
        blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        blob_client = blob_service_client.get_blob_client(container="processedresults", blob=json_filename)
        
        blob_client.upload_blob(json_bytes, overwrite=True)
        logging.info("JSON extraction saved successfully.")

    except Exception as e:
        logging.error(f"Error during processing: {str(e)}")