// Names for the codes used in PetFinder.my listings. Credit: PetFinder.my, from the label files of its Kaggle
// adoption competition. Breeds are only those our model tells apart; it treats every other breed the same way.
// Each entry is [code, name], in the order the form shows them.

export const BREEDS = {
  1: [
    [307, "Mixed breed"], [20, "Beagle"], [26, "Belgian Shepherd Malinois"], [39, "Border Collie"],
    [49, "Bull Terrier"], [50, "Bullmastiff"], [60, "Chihuahua"], [69, "Cocker Spaniel"], [70, "Collie"],
    [72, "Corgi"], [75, "Dachshund"], [76, "Dalmatian"], [78, "Doberman Pinscher"], [103, "German Shepherd Dog"],
    [109, "Golden Retriever"], [117, "Hound"], [119, "Husky"], [128, "Jack Russell Terrier"],
    [141, "Labrador Retriever"], [147, "Maltese"], [152, "Miniature Pinscher"], [169, "Pekingese"],
    [173, "Pit Bull Terrier"], [178, "Pomeranian"], [179, "Poodle"], [182, "Pug"], [189, "Rottweiler"],
    [195, "Schnauzer"], [200, "Shar Pei"], [205, "Shih Tzu"], [206, "Siberian Husky"], [207, "Silky Terrier"],
    [213, "Spitz"], [218, "Terrier"], [239, "Yellow Labrador Retriever"], [0, "Other breed"],
  ],
  2: [
    [266, "Domestic Short Hair"], [241, "Abyssinian"], [242, "American Curl"], [243, "American Shorthair"],
    [247, "Bengal"], [249, "Bobtail"], [250, "Bombay"], [251, "British Shorthair"], [252, "Burmese"], [254, "Calico"],
    [264, "Domestic Long Hair"], [265, "Domestic Medium Hair"], [276, "Maine Coon"], [282, "Oriental Long Hair"],
    [283, "Oriental Short Hair"], [285, "Persian"], [288, "Ragdoll"], [289, "Russian Blue"], [292, "Siamese"],
    [295, "Singapura"], [299, "Tabby"], [300, "Tiger"], [303, "Tortoiseshell"], [306, "Tuxedo"], [0, "Other breed"],
  ],
};

export const COLOURS = [
  [1, "Black"], [2, "Brown"], [3, "Golden"], [4, "Yellow"], [5, "Cream"], [6, "Gray"], [7, "White"],
];

export const STATES = [
  [41336, "Johor"], [41325, "Kedah"], [41367, "Kelantan"], [41401, "Kuala Lumpur"], [41415, "Labuan"],
  [41324, "Melaka"], [41332, "Negeri Sembilan"], [41335, "Pahang"], [41330, "Perak"], [41380, "Perlis"],
  [41327, "Pulau Pinang"], [41345, "Sabah"], [41342, "Sarawak"], [41326, "Selangor"], [41361, "Terengganu"],
];

export const TYPES = [[1, "Dog"], [2, "Cat"]];
export const GENDERS = [[1, "Male"], [2, "Female"], [3, "Mixed group"]];
export const SIZES = [[1, "Small"], [2, "Medium"], [3, "Large"], [4, "Extra large"], [0, "Not sure"]];
export const FURS = [[1, "Short"], [2, "Medium"], [3, "Long"]];
export const YES_NO = [[1, "Yes"], [2, "No"], [3, "Not sure"]];
export const HEALTH = [[1, "Healthy"], [2, "Minor injury"], [3, "Serious injury"]];

export const nameOf = (list, code) => list.find(([value]) => value === code)?.[1] ?? "Not known";
