# ENIIG UNSHAARAAI SHAGAA AHAA
#Garch ireh resultUudiin haray gewel ta nuguu share drive dotor baigaa "bank_tanih.ipynb"-iig neg haraad uzeerei.
#income_delgerengui_query, expense_delgerengui_query hoyor n togtmol shinechlegdeed ywnaa ene hoyor type_2-g gargaj baigaa 

def remove_dawhardsan_guilgee(df):
    cleaned_df = df.drop_duplicates()
    return cleaned_df

def dans_hoorond_guilgee_ylgah(merged_df):
    uuriin_accountuud = merged_df['user_account_no'].unique()
    merged_df['transaction_type'] = np.where(merged_df['transfer_account'].isin(uuriin_accountuud),
                                             'Өөрийн данс хооронд гүйлгээ',
                                             'Өөрийн данс хооронд бус гүйлгээ')
    return merged_df

###convertors.py aas garch irsen result n negtgesen_olon_huulga bolno

removed_duplicates = remove_dawhardsan_guilgee(negtgesen_olon_huulga)

added_transaction_type = dans_hoorond_guilgee_ylgah(removed_duplicates)

adding_type_2_column = added_transaction_type

#sqldf zoriulad type soliw columnuudin

adding_type_2_column['datetime_column'] = adding_type_2_column['datetime_column'].astype(str)
adding_type_2_column['user_account_no'] = adding_type_2_column['user_account_no'].astype(int)
adding_type_2_column['transfer_account'] = adding_type_2_column['transfer_account'].round().astype(int)

df = adding_type_2_column

# QUERIES ORLOGO

income_query = """
    SELECT * FROM df
    WHERE type_1 = 'Income'
"""
income = sqldf(income_query)

income_delgerengui_query = """SELECT *,
  CASE
    WHEN description LIKE '%НОГДОЛ АШИГ%' THEN 'Хувьцаа, ногдол ашиг'
    WHEN description LIKE '%цалин%' THEN 'Цалин Орлого'
    WHEN description LIKE '%Merchant haalt:%' OR description LIKE '%Картын хаалт :%' OR description LIKE '%SETTLEMENT%' THEN 'POS Орлого'
    WHEN description LIKE '%НӨАТ-ЫН БУЦААН%' THEN 'НӨАТ буцаан олголт'
    WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн орлого'
    WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account = 0 THEN 'ATM Бэлэн орлого'
    ELSE 'Other income'
  END AS type_2
FROM income
"""
income_delgerengui = sqldf(income_delgerengui_query)

# QUERIES ZARLAGA

expense_query = """
    SELECT * FROM df
    WHERE type_1 = 'Expense'
"""
expense = sqldf(expense_query)
expense_delgerengui_query = """SELECT *,
    CASE
        WHEN description LIKE '%ХУРААМЖ%' OR description LIKE '%ШИМТГЭЛ%' OR description LIKE '%шимтгэл%' OR description LIKE '%хураамж%' OR description LIKE '%ХАДГАЛАМЖ/ДАНС/ХОЛ/ХУРААМЖ%' THEN 'Шимтгэл хураамжийн зарлага'
        WHEN branch_no = 5119 THEN 'Хадгаламж зарлага'
        WHEN description LIKE '%ЗЭЭЛ АВТО ТӨЛӨЛТ%' THEN 'Зээл төлөлт зарлага'
        WHEN branch_no = '5046' THEN 'Зээл төлөлт зарлага'
        WHEN description LIKE 'TRF=%MT%' THEN 'Шатахууны зарлага'
        WHEN description LIKE 'TRF=%SHUNKHLAI%' THEN 'Шатахууны зарлага'
        WHEN description LIKE '%shts%' THEN 'Шатахууны зарлага'
        WHEN description LIKE '%taobao%' THEN 'Taobao зарлага'
        WHEN description LIKE '%fb.me%' THEN 'FB Ad зарлага'
        WHEN description LIKE '%turees%' OR description LIKE '%түрээс%' THEN 'Түрээсийн зарлага'
        WHEN description LIKE '%orlogo%' THEN 'Орлогоо зарлагадав'
        WHEN description LIKE '%zeel%' OR description LIKE '%зээл%' THEN 'Зээл төлөлт зарлага'
        WHEN description LIKE '%tsalin%' OR description LIKE '%цалин%' THEN 'Цалингийн зарлага'
        WHEN description LIKE '%unitel%' OR description LIKE '%mobicom%' OR description LIKE '%gmobile%' OR description LIKE '%skytel%' OR description LIKE '%ondo%' THEN 'Үүрэн холбооны зарлага'
        WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
        WHEN branch_no IN (5175, 5075, 5720, 5047) OR (branch_no = 5045 AND transfer_account = 0) THEN 'ATM Бэлэн зарлага'
        WHEN branch_no = 5045 AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
        WHEN branch_no = '5008' AND type_1 = 'Expense' THEN 'Картын бусад зарлага'
        WHEN branch_no = '5000' AND type_1 = 'Expense' THEN 'Дижитал бусад зарлага'
        ELSE 'Бусад зарлага'
    END AS type_2
FROM expense"""
expense_delgerengui = sqldf(expense_delgerengui_query)
expense_delgerengui


# QUERY Давтамж олон харьцдаг данс - Зарлага
# Define your SQL-like query
expense_source = """
SELECT transfer_account, sum(txn_amount) as 'total_amount', count(*) as 'transaction_frequency'
FROM df
WHERE type_1 = 'Expense' AND transfer_account != 0
GROUP BY transfer_account
HAVING COUNT(*) > 2
ORDER BY transaction_frequency desc
"""

# Execute the query
expense_frq_amt = sqldf(expense_source)
expense_frq_amt

# QUERY Давтамж олон харьцдаг данс - Орлого
# Define your SQL-like query
income_source = """
SELECT transfer_account, sum(txn_amount) as 'total_amount', count(*) as 'transaction_frequency'
FROM df
WHERE type_1 = 'Income' AND transfer_account != 0
GROUP BY transfer_account
HAVING COUNT(*) > 2
ORDER BY total_amount desc
"""

# Execute the query
result_df = sqldf(income_source)
result_df


rule_finalised_dataframe = pd.concat([expense_delgerengui, income_delgerengui], ignore_index=True)
rule_finalised_dataframe
