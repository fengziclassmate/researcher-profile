# Geoffrey Hinton, University of Toronto

```text
$researcher-profile Geoffrey Hinton, University of Toronto
```

**What should a neural network compare a real example with?** Imagine a handwritten 3. Three papers by Geoffrey Hinton and his collaborators suggest three answers. Compare it with an image the network generates, with a rough reconstruction, or with the very same image labeled 8. That last choice raises a testable question. Does the 8 have to be a plausible mistake for *this particular 3*?

## How the comparison changed

Hinton [earned his AI doctorate at Edinburgh](https://www.cs.toronto.edu/~hinton/shortcv.pdf#page=1) in 1978 and joined Toronto in 1987 after five years at Carnegie Mellon. He returned to Toronto in 2001 after directing UCL’s Gatsby Unit, became professor emeritus in 2014 and worked part-time at Google from 2013 to 2023.

**1985. Let the network run freely.** [David Ackley, Hinton and Terrence Sejnowski](https://www.cs.toronto.edu/~hinton/absps/cogscibm.pdf) compared how often two units activate together when a Boltzmann machine sees training data and when it runs freely. A connection grows stronger if the pair activates together more often in the first condition. Both measurements require equilibrium, which can take a long time.

**2002. Stop after one reconstruction.** In [sections 7–8 of his solo paper](https://www.cs.toronto.edu/~hinton/absps/nccd.pdf#page=10), Hinton described training a restricted Boltzmann machine on 8,000 handwritten digits. For each image the model sampled hidden features and reconstructed pixel probabilities once. Comparing the original with this reconstruction approximates the gradient of a different objective, contrastive divergence. In [his Nobel lecture](https://www.cs.toronto.edu/~hinton/absps/nobelboltzmann.pdf), Hinton recalls initially mistaking successful learning for evidence of equilibrium.

**2022. Keep the image and change the label.** In Hinton’s [Forward-Forward preprint, section 3.3](https://www.cs.toronto.edu/~hinton/absps/FFXfinal.pdf#page=5), each layer learns to score a correct image–label pair above an incorrect pair using the sum of squared activations. This avoids sending error derivatives back through the whole network. On MNIST, Hinton reported 1.36% test error after 60 epochs and estimated about 20 epochs for similar performance with backpropagation.

```mermaid
flowchart TD
    accTitle: Two branches of learning by comparison
    accDescr: Contrastive divergence shortens sampling in a restricted Boltzmann machine. Forward-Forward draws separately on Boltzmann machines and noise contrastive estimation.
    BM["Boltzmann machines"] -->|Shorter sampling in the restricted model| CD["Contrastive divergence"]
    BM -->|Inspiration| FF["Forward-Forward"]
    NCE["Noise contrastive estimation"] -->|Inspiration| FF
```

Hinton credits both influences on Forward-Forward in [section 2](https://www.cs.toronto.edu/~hinton/absps/FFXfinal.pdf#page=2).

## Where the public record leads

The [2026 International AI Safety Report](https://internationalaisafetyreport.org/sites/default/files/2026-02/ai-safety-report-2026-extended-summary-for-policymakers.pdf#page=26) lists Hinton as a senior adviser. He coauthored a [September preprint on automating AI research](https://arxiv.org/abs/2609.36054) and joined a [November discussion on AI governance](https://aisfoundation.ai/hinton-lectures). My inference is that monitoring research automation could become a priority if AI shortens the time to independently verified advances. Faster coding with unchanged experimental throughput would weaken that case. I found no recent confirmation that Hinton leads an active Forward-Forward project.

## Student pilot — does the wrong label fit the image?

[Naruki Shirahama (2026)](https://www.jstage.jst.go.jp/article/jislr/3/1/3_5/_html/-char/en) already compared two ways to select difficult wrong labels. Scoring every label throughout training reduced mean error by 0.362 percentage points versus switching to a one-pass approximation after epoch 20 (5,000 held-out MNIST images, ten paired seeds). Was the benefit specific to individual images, or did the model simply practice frequent class confusions?

Test whether **image-specific mistakes improve generalization to new writers** with [UCI Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) (CC BY 4.0).

1. Check that each row has 64 pixel counts and a digit label. Keep the supplied split of 30 training writers and 13 test writers. Append ten label indicators to preserve all 64 counts.
2. Train a small Forward-Forward model with random wrong labels for ten epochs. Freeze a copy and record its highest-scoring wrong label per training image. Shuffle these labels once within each true digit. Verify that the same number of 3s get paired with 8s and likewise for every pair. Stop if the shuffle barely changes any assignments.
3. From the same checkpoint, train for 20 more epochs with matched, shuffled or uniformly random wrong labels. Fix architecture, batch order and optimizer. Score all ten labels at test time.
4. Use five paired seeds to estimate variability. Report shuffled minus matched error in percentage points per seed. Consistently nonpositive differences weaken the hypothesis. Mixed signs leave it unresolved.

## Reading order

1. [Forward-Forward, §3.3](https://www.cs.toronto.edu/~hinton/absps/FFXfinal.pdf#page=5) — What exactly changes between passes?
2. [Shirahama, §6.3](https://www.jstage.jst.go.jp/article/jislr/3/1/3_5/_html/-char/en) — Which explanation did the experiment leave open?
3. [Contrastive divergence, equation 7.4](https://www.cs.toronto.edu/~hinton/absps/nccd.pdf#page=11) — Which expectation did Hinton replace?

## Coverage as of 12 December 2026

I checked [Hinton’s Scholar profile](https://scholar.google.com/citations?user=JicYPdAAAAAJ) through its last page. The nine saved pages contained 844 index records. Normalizing titles flagged 46 groups for review. These counts describe the index, which includes multiple versions of some works. I used [Hinton’s bibliography](https://www.cs.toronto.edu/~hinton/papers.html), examined the three methods papers and checked recent reports, preprints and external work on negative sampling. I verified UCI’s file listing and license. The pilot remains a proposal and its novelty is unconfirmed.
