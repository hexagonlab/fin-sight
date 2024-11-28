def mbank_convert(pdf_path): 
    table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
    all_rows = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables(table_settings)
            for table in tables:
                all_rows.extend(table)
    df = pd.DataFrame(all_rows)
    df.columns = df.iloc[0]
    df = df[1:].reset_index(drop=True)
    #df = df.iloc[1:-1].reset_index(drop=True)
    df.rename(columns={
        'Гүйлгээний огноо': 'datetime_column_date',
        'Гүйлгээний дугаар': 'journal_no',
        'Гүйлгээний утга': 'description',
        'Хаанаас хаашаа': 'where_to_where',
        'Орлого': 'income',
        'Зарлага': 'expense',
        'Үлдэгдэл': 'balance',

        '№': 'iluu',
        'Байршил': 'branch_no',
        'Харьцсан\nдансны нэр': 'transfer_account_name',
        'Банкны\nнэр':'transfer_account_bank',
        'Харьцсан\nдансны дугаар': 'transfer_account',
        'Дансны нэр': 'transfer_account_name',
        'Банкны нэр': 'transfer_account_bank',
        'Ханш': 'currency'}, inplace=True)
    df['datetime_column_date'].replace('', np.nan, inplace=True)

    def combine_rows(df):
        result = []
        temp_row = None

        for index, row in df.iterrows():
            if pd.notna(row['datetime_column_date']):
                if temp_row is not None:
                    result.append(temp_row)
                temp_row = row.copy()
            else:
                if not row.empty:
                    for col in df.columns:
                        if pd.notna(row[col]):
                            if pd.notna(temp_row[col]):
                                temp_row[col] += " " + row[col]  # Concatenate values with space separation
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    df = combine_rows(df)

    df['datetime_column'] = pd.to_datetime(df['datetime_column_date'],errors='coerce', infer_datetime_format=True)

    df['datetime_column'] = pd.to_datetime(df['datetime_column_date'],errors='coerce', infer_datetime_format=True)
    df['datetime_column'] = df['datetime_column'].dt.strftime('%Y/%m/%d %H:%M')
    df['datetime_column'] = pd.to_datetime(df['datetime_column'], format='%Y/%m/%d %H:%M')
    df.drop(['datetime_column_date'], axis=1, inplace=True)
    df = df.replace('\n', ' ', regex=True)

    df['balance'] = df['balance'].apply(lambda x: str(x).replace(",","")).astype('float32')


    df['income'] = df['income'].replace("-", "0") \
                              .apply(lambda x: str(x).split(" ")[0].replace(",", "")) \
                              .astype('float32')
    df['expense'] = df['expense'].replace("-", "0") \
                              .apply(lambda x: str(x).split(" ")[0].replace(",", "")) \
                              .astype('float32')
    df['type_1'] = np.where(df['income'] == 0, 'Expense', np.where(df['expense'] == 0, 'Income', 'Income'))
    df['txn_amount'] = df['income'] + df['expense']
    df['branch_no'] = df['journal_no'].str.split(' ').str[1]

    desired_columns = ['datetime_column', 'branch_no', 'transfer_account','transfer_account_name','description','balance','txn_amount','type_1']
    df = df[desired_columns]

    df['txn_amount'] = df['txn_amount'].astype('float64')
    df['transfer_account'] = df['transfer_account'].replace(['', ' '], pd.NA)
    df['transfer_account'] = df['transfer_account'].fillna(0)
    df['transfer_account'] = df['transfer_account'].astype(int)
    df['transfer_account_name'] = df['transfer_account_name'].str.upper()
    constant_values_df = tabula.read_pdf(input_pdf_path, pages=1, stream=True, encoding='utf-8',
                        pandas_options={'header': None}, area=(0.00,00.00,250.00,820.00),
                        multiple_tables=True, silent=True)
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    user_name = df_constant_values.iloc[3, 0]
    user_name = user_name.replace('Дансны эзэмшигчийн нэр: ', '')
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        first_name, last_name = name_parts
    #first_name, last_name = user_name.split(" ")
    account_number = df_constant_values.iloc[2, 0]

    #account_number = account_number.replace('Дансны дугаар: ', '')
    #account_number = account_number[-12:]

    account_number = account_number.replace('Дансны дугаар:', '')
    if " MNT" in account_number:
        account_number = account_number.replace(" MNT", "")
        account_number = account_number[-12:]
    else:
        account_number = account_number[-12:]
    df['user_account_no'] = account_number
    df['last_name'] = last_name
    df['first_name'] = first_name
    df['bank_name'] = "М БАНК"
    df['user_account_no'] = df['user_account_no'].astype('int64')
    return df
