
# dawtamj table
zardal_dawtamj = """
SELECT 
    transfer_account, 
    MIN(transfer_account_name) AS transfer_account_name, 
    SUM(txn_amount) AS total_amount, 
    COUNT(*) AS transaction_frequency
FROM rule_finalised_dataframe
WHERE type_1 = 'Expense' 
    AND transfer_account != 0
    AND type_2 = 'Дижитал шилжүүлгийн бусад зарлага'
GROUP BY transfer_account
HAVING COUNT(*) > 5
ORDER BY transaction_frequency DESC
"""
zardal_dawtamj_table = sqldf(zardal_dawtamj)


orlogo_dawtamj = """
SELECT 
    transfer_account, 
    MIN(transfer_account_name) AS transfer_account_name, 
    SUM(txn_amount) AS total_amount, 
    COUNT(*) AS transaction_frequency
FROM rule_finalised_dataframe
WHERE type_1 = 'Income' 
    AND transfer_account != 0
    AND type_2 in ('Бусад орлого', 'Бизнес орлого')
GROUP BY transfer_account
HAVING COUNT(*) > 2
ORDER BY transaction_frequency DESC
"""
orlogo_dawtamj_table = sqldf(orlogo_dawtamj)
