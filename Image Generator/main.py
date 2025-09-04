from diffusers import StableDiffusionPipeline
import torch

pipe = StableDiffusionPipeline.from_pretrained(
    "runwayml/stable-diffusion-v1-5",
    torch_dtype=torch.float32
)
pipe.to("cpu")

prompt = "A fantasy castle in the clouds at sunset"
image = pipe(prompt).images[0]
image.save("output.png")
print("Image saved as output.png")
