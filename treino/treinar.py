"""Ajusta uma MobileNetV3-small binaria nos recortes de `dados/` (cab ou tro)."""

import sys
import time

import torch
import torchvision as tv
from torch import nn
from torchvision import transforms as T

EPOCHS = 8


def main(kind: str) -> None:
    torch.manual_seed(0)
    norm = T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    train_tf = T.Compose([T.RandomResizedCrop(96, scale=(0.75, 1.0), ratio=(0.85, 1.18)),
                          T.RandomHorizontalFlip(), T.ColorJitter(0.25, 0.25, 0.15, 0.02),
                          T.ToTensor(), norm])
    valid_tf = T.Compose([T.Resize((96, 96)), T.ToTensor(), norm])
    train = tv.datasets.ImageFolder(f"dados/train/{kind}", train_tf)
    valid = tv.datasets.ImageFolder(f"dados/valid/{kind}", valid_tf)
    counts = torch.bincount(torch.tensor(train.targets)).float()
    weights = (counts.sum() / counts)[torch.tensor(train.targets)]
    sampler = torch.utils.data.WeightedRandomSampler(weights, len(train))
    train_dl = torch.utils.data.DataLoader(train, batch_size=64, sampler=sampler, num_workers=4)
    valid_dl = torch.utils.data.DataLoader(valid, batch_size=128, num_workers=2)

    model = tv.models.mobilenet_v3_small(weights=tv.models.MobileNet_V3_Small_Weights.DEFAULT)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, 2)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=EPOCHS * len(train_dl))
    best = 0.0
    for epoch in range(EPOCHS):
        model.train()
        started = time.time()
        for x, y in train_dl:
            opt.zero_grad()
            nn.functional.cross_entropy(model(x), y, label_smoothing=0.05).backward()
            opt.step()
            sched.step()
        model.eval()
        hits = total = 0
        with torch.no_grad():
            for x, y in valid_dl:
                hits += (model(x).argmax(1) == y).sum().item()
                total += len(y)
        acc = hits / total
        print(f"epoca {epoch + 1}: valid {acc:.3f} ({time.time() - started:.0f}s)", flush=True)
        if acc >= best:
            best = acc
            torch.save(model.state_dict(), f"mnv3s_{kind}.pt")
    print("melhor", best)


if __name__ == "__main__":
    main(sys.argv[1])
