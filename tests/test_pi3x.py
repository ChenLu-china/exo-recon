import numpy as np
import pytest

from experiments.aha3d.pi3x_reference import resize_k, scale_from_baselines, unproject


def test_pixel_centers_and_fixed_rig():
    k = resize_k(np.array([[100, 0, 9.5], [0, 80, 4.5], [0, 0, 1]]), [20, 10], [10, 5])
    np.testing.assert_allclose(k, [[50, 0, 4.5], [0, 40, 2], [0, 0, 1]])
    pose = np.eye(4)
    pose[:3, 3] = [1, 2, 3]
    local, world = unproject(np.array([[[2.0]]]), k[None], pose[None])
    np.testing.assert_allclose(local[0, 0, 0], [-0.18, -0.1, 2])
    np.testing.assert_allclose(world[0, 0, 0], [0.82, 1.9, 5])


def test_baseline_scale_and_degenerate_rig():
    fixed = np.tile(np.eye(4), (3, 1, 1))
    fixed[:, 0, 3] = [0, 2, 6]
    predicted = fixed.copy()
    predicted[:, 0, 3] = [7, 8, 10]
    scale, errors = scale_from_baselines(fixed, predicted)
    assert scale == 2
    np.testing.assert_allclose(errors, 0)
    predicted[1] = predicted[0]
    with pytest.raises(ValueError, match="Degenerate"):
        scale_from_baselines(fixed, predicted)
