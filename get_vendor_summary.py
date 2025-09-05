import sqlite3
import pandas as pd
import logging
from ingestion_db import ingest_db
import time
import os

os.makedirs("logs", exist_ok=True)


logging.basicConfig(
    filename="logs/get_vendor_summary.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a",   
    force=True      
)

def create_vendor_summary(conn):
    """This function will merge the different tables to get the overall vendor summary and adding new columns to resultant data"""
    vendor_sales_summary = pd.read_sql_query("""
                                        with FreightSummary AS 
                                         (SELECT VendorNumber,
                                         SUM(Freight) as TotalFreight_Cost FROM vendor_invoice 
                                         GROUP BY VendorNumber),
                                             
                                         PurchaseSummary AS
                                         (SELECT p.VendorNumber, p.VendorName, p.Brand,
                                         p.Description, p.PurchasePrice, pp.Volume, pp.Price as ActualPrice,
                                         SUM(p.Quantity) as TotalPurchaseQuantity, SUM(p.Dollars) as TotalPurchaseDollars from purchases p
                                         JOIN purchase_prices pp ON p.Brand= pp.Brand
                                         where p.PurchasePrice>0
                                         Group by p.VendorNumber, p.VendorName, p.Brand, p.Description, p.PurchasePrice, pp.Price, pp.Volume),
                                             
                                         SalesSummary AS(
                                         Select VendorNO, Brand, Sum(SalesDollars) as TotalSalesDollars, Sum(SalesPrice) as TotalSalesPrice,
                                         sum(SalesQuantity) as TotalSalesQuantity, sum(ExciseTax) as TotalExciseTax
                                         From sales2 Group by VendorNO, Brand)
                                             
                                         SELECT ps.VendorNumber, ps.VendorName, ps.Brand, ps.Description, ps.PurchasePrice, ps.Volume, ps.ActualPrice,
                                                ps.TotalPurchaseQuantity, ps.TotalPurchaseDollars,ss.TotalSalesDollars, ss.TotalSalesPrice,
                                                ss.TotalSalesQuantity, ss.TotalExciseTax, fs.TotalFreight_Cost
                                         FROM PurchaseSummary ps
                                         LEFT JOIN SalesSummary ss ON ps.VendorNumber = ss.VendorNO AND ps.Brand = ss.Brand
                                         LEFT JOIN FreightSummary fs ON ps.VendorNumber = fs.VendorNumber
                                         ORDER BY ps.TotalPurchaseDollars DESC""", conn)
    vendor_sales_summary.to_csv("vendor_sales_summary.csv", index=False)
    print("✅ CSV file created: vendor_sales_summary.csv")
    return vendor_sales_summary


def clean_data(df):
     """This function will clean the data by converting columns to appropriate data types and handling missing values"""
    #Changing Datatypes to Float
     df['Volume']=df['Volume'].astype('float')
     #Filling missing Values with Zero
     df.fillna(0, inplace=True)

     #Removing Spaces fron the Categorical Columns
     df['VendorName'] = df['VendorName'].str.strip()
     df['Description'] = df['Description'].str.strip()

     #Adding new colunns for better analysis

     df['Gross_Profit'] = df['TotalSalesDollars']- df['TotalPurchaseDollars']
     df['Profit_Margin']= (df['Gross_Profit'] / df['TotalSalesDollars'])* 100
     df['Stock_Turnover'] = df['TotalSalesQuantity'] / df['TotalPurchaseQuantity']
     df['SalesToPurchaseRatio'] = df['TotalSalesDollars'] / df['TotalPurchaseDollars']
     
     return df


if __name__ == "__main__":

    
    conn = sqlite3.connect('inventory1.db')

    start1 = time.time()
    logging.info("Creating Vendor Summary Table.......")
    summary_df = create_vendor_summary(conn)
    logging.info(summary_df.head())
    end1 = time.time()
    total_time = (end1 - start1) / 60
    logging.info(f"Total time taken to create vendor summary: {total_time} minutes") 
  
    start2 = time.time()
    logging.info("Cleaning data........")   
    cleaned_df = clean_data(summary_df)
    logging.info(cleaned_df.head())
    end2 = time.time()
    total_time = (end2 - start2) / 60    
    logging.info(f"Total time taken to clean data: {total_time} minutes")

    start3 = time.time()
    logging.info("Ingesting cleaned data into database........")
    ingest_db(cleaned_df, 'vendor_sales_summary', conn)
    logging.info("Ingestion complete.")
    end3 = time.time()
    total_time = (end3 - start3) / 60
    logging.info(f"Total time taken for ingestion: {total_time} minutes")   

    

    print("✅ CSV file created: vendor_sales_summary.csv")




