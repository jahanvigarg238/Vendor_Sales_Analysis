import pandas as pd
import os
from sqlalchemy import create_engine
import logging
import time
import sys

logging.basicConfig(
    filename='logs/ingestion_db.log',
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filemode='a'
)

engine = create_engine('sqlite:///inventory1.db')


def ingest_db(df,table_name, engine):
    '''This function will ingest the dataframe into the database'''
    df.to_sql(table_name, con=engine, if_exists='replace', index=False)


def load_raw_data():
    '''This function will load the csv as a dataframe and ingest it into the database'''
    start=time.time()
    for file in os.listdir('data'):
        if '.csv' in file:
            df = pd.read_csv('data/'+file)
            print(df.shape)
            logging.info(f" Ingesting {file} in db")
            ingest_db(df ,file [:-4] , engine)
    
    end=time.time()
    total_time = (end - start)/60
    logging.info("---------Ingestion completed---------")
    logging.info(f"Total time taken for ingestion: {total_time} minutes")
    print("All files processed.")
    


if __name__ == "__main__":
    load_raw_data()
    print("Ingestion complete. Exiting.")
   