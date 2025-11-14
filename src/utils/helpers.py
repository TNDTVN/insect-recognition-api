def resize_image(image, target_size):
    from PIL import Image
    from io import BytesIO

    img = Image.open(BytesIO(image))
    img = img.resize(target_size, Image.ANTIALIAS)
    img_byte_arr = BytesIO()
    img.save(img_byte_arr, format='JPEG')
    return img_byte_arr.getvalue()

def validate_image_format(image):
    import imghdr

    valid_formats = ['jpeg', 'png', 'gif']
    image_format = imghdr.what(None, h=image)
    return image_format in valid_formats and image_format in valid_formats

def generate_thumbnail(image, size=(128, 128)):
    from PIL import Image
    from io import BytesIO

    img = Image.open(BytesIO(image))
    img.thumbnail(size)
    img_byte_arr = BytesIO()
    img.save(img_byte_arr, format='JPEG')
    return img_byte_arr.getvalue()