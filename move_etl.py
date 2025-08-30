import pandas as pd
import os
import io
from azure.storage.blob import BlobServiceClient, BlobClient
from dotenv import load_dotenv

move_df = pd.read_csv(r'move_logistics_data.csv')

move_df = move_df.fillna({
    'Unit_Price': move_df['Unit_Price'].mean(),
    'Totak_Cost': move_df['Total_Cost'].mean(),
    'Discount_Rate': 0.0,
    'Return_Reason': 'Unknown'
}, inplace=True)

move_df['Date'] = pd.to_datetime(move_df['Date'])

# Customer table
customer_df = move_df[['Customer_ID', 'Customer_Name', 'Customer_Phone', 'Customer_Email', 'Customer_Address']].copy().drop_duplicates().reset_index(drop=True)

customer_df.head()

# Product table
product_df = move_df[['Product_ID', 'Quantity', 'Unit_Price', 'Discount_Rate','Product_List_Title']].copy().drop_duplicates().reset_index(drop=True)

transaction_fact = move_df.merge(customer_df, on=['Customer_ID', 'Customer_Name', 'Customer_Phone', 'Customer_Email', 'Customer_Address'], how='left') \
                          .merge(product_df, on=['Product_ID', 'Quantity', 'Unit_Price', 'Discount_Rate','Product_List_Title'], how='left') \
                                [['Transaction_ID', 'Date', 'Customer_ID', 'Product_ID', 'Total_Cost', 'Sales_Channel', 'Order_Priority', 'Warehouse_Code', 'Ship_Mode', 'Delivery_Status', 'Customer_Satisfaction', 'Item_Returned', 'Return_Reason', 'Taxable', 'Region', 'Country']]

transaction_fact['Date'] = transaction_fact['Date'].astype('datetime64[us]')

customer_df.to_csv(r'dataset/customer.csv', index=True)
product_df.to_csv(r'dataset/product.csv', index=True)
transaction_fact.to_csv(r'dataset/transaction_fact.csv', index=True)


# Setting up the Azure block connecion
load_dotenv()

connect_str = os.getenv('CONNECT_STR')
blob_service_client = BlobServiceClient.from_connection_string(connect_str)

container_name = os.getenv('CONTAINER_NAME')
container_client = blob_service_client.get_container_client(container_name)


# Function to load the data into Azure block storage as a parquet file
def upload_df_to_blob_as_parquet(df, container_client, blob_name):
    buffer = io.BytesIO()
    df.to_parquet(buffer, index=False)
    buffer.seek(0)
    blob_client = container_client.get_blob_client(blob_name)
    blob_client.upload_blob(buffer, blob_type="BlockBlob", overwrite=True)
    print(f'{blob_name} uploaded to blob storage successfully')


upload_df_to_blob_as_parquet(customer_df, container_client, 'rawdata/customer.parquet')
upload_df_to_blob_as_parquet(product_df, container_client, 'rawdata/product.parquet')
upload_df_to_blob_as_parquet(transaction_fact, container_client, 'rawdata/transaction_fact.parquet')