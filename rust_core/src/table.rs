/* Copyright 2021 Google LLC
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

/* SA-IS suffix array construction algorithm.
 *
 * This module implements the SA-IS (Suffix Array by Induced Sorting)
 * algorithm for O(n) suffix array construction. It is based on Andrew
 * Gallant's suffix array implementation, modified to use u64 indices
 * (for large files) and byte arrays instead of UTF-8 strings.
 *
 * The full implementation is in the upstream repository:
 *   https://github.com/google-research/deduplicate-text-datasets
 *
 * Reference:
 *   Nong, Ge, Sen Zhang, and Wai Hong Chan. "Two Efficient Algorithms
 *   for Linear Time Suffix Array Construction." IEEE Transactions on
 *   Computers 60.10 (2011): 1471-1484.
 */
