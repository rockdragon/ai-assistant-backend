import os
import base64

def encode_file_path(f: str):
    return base64.b64encode(f.encode('utf-8')).decode('utf-8')

def decode_file_path(bs: str):
    return str(base64.b64decode(bs), 'utf-8')

if __name__ == '__main__':
    out_path = 'samples/responses/konbanwa.wav'
    full_path = os.path.join(os.getcwd(), out_path)
    encoded_path = encode_file_path(full_path)
    print(encoded_path)
    print(decode_file_path(encoded_path))
