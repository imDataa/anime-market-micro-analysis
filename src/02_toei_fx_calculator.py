import pandas as pd
import yfinance as yf
import os

# We no longer disable SSL because certifi is up-to-date on your machine
# os.environ['CURL_CA_BUNDLE'] = '' 

def get_fiscal_year_fx(start_fy=2016, end_fy=2025):
    print(f"Downloading USD/JPY data from FY{start_fy} to FY{end_fy}...")
    
    start_date = f"{start_fy - 2}-03-01" 
    end_date = f"{end_fy}-04-15"
    
    # 1. Download
    jpy_data = yf.download("JPY=X", start=start_date, end=end_date)
    
    # 2. Safety check: Verify if yfinance failed and try another Ticker
    if jpy_data.empty:
        print("Error: Yahoo Finance returned no data with 'JPY=X'. Retrying with 'USDJPY=X'...")
        jpy_data = yf.download("USDJPY=X", start=start_date, end=end_date)
        
        if jpy_data.empty:
            raise ValueError("Download failed. Your firewall or a network setting is blocking yfinance.")
            
    # 3. Fix for newer versions of yfinance (which sometimes return a MultiIndex)
    if isinstance(jpy_data.columns, pd.MultiIndex):
        close_prices = jpy_data['Close'].iloc[:, 0]
    else:
        close_prices = jpy_data['Close']
        
    df = pd.DataFrame({'Close': close_prices})
    df.index = pd.to_datetime(df.index)
    
    # 4. Fiscal year filter
    def get_jp_fiscal_year(date):
        return date.year + 1 if date.month >= 4 else date.year

    df['Fiscal_Year'] = df.index.map(get_jp_fiscal_year)
    
    # Keep only the relevant years
    fy_data = df[(df['Fiscal_Year'] >= start_fy) & (df['Fiscal_Year'] <= end_fy)]
    
    # Calculate averages
    fy_avg = fy_data.groupby('Fiscal_Year')['Close'].mean().reset_index()
    fy_avg.rename(columns={'Close': 'usdjpy_fy_avg'}, inplace=True)
    fy_avg['usdjpy_fy_avg'] = fy_avg['usdjpy_fy_avg'].round(2)
    
    return fy_avg

if __name__ == "__main__":
    df_fx = get_fiscal_year_fx(2016, 2025)
    
    import os
    os.makedirs("data/raw", exist_ok=True)
    output_filename = "data/raw/usdjpy_fiscal_toei.csv"
    df_fx.to_csv(output_filename, index=False)
    
    print("\nCalculation complete. Here are the average rates by fiscal year:")
    print(df_fx.to_string(index=False))
    print(f"\nFile saved as: {output_filename}")