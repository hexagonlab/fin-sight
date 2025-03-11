# Project Name

A brief description of your project.

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Contributing](#contributing)
- [License](#license)

## Installation

1. Clone the repository:

    ```bash
    git clone https://github.com/hexagonlab/fin-sight.git
    ```

2. Install the dependencies:

    ```bash
    poetry install
    ```

## Usage

1. Start the api server:

    ```bash
    uvicorn api.main:app --port 8081
    ```

2. Start the car server:

    ```bash
    uvicorn car.main:app --port 8082
    ```

3. Open your browser and navigate to `http://localhost:8000` to access the API.

## Testing convertors

test.py дотор Файлаа file_path parameter дээр зааж өгөөд ажиллуулна. 

```bash
cd api
python test.py
```

## API Documentation

The API documentation can be found at `http://localhost:8000/docs`.

## Contributing

Contributions are welcome! Please follow the guidelines in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

This project is licensed under the [MIT License](LICENSE).